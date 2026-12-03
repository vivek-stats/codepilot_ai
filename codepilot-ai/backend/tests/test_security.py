"""Real Docker-backed security verification suite for CodePilot AI Stage 2 sandbox."""
import os
import subprocess
import unittest
from app.runner import _execute, IMAGE_ALLOWLIST, _docker_available
from app.config import settings


@unittest.skipUnless(_docker_available(), "Docker daemon not available")
class TestSandboxSecurity(unittest.TestCase):
    """Rigorous security test suite testing container isolation and resource boundaries."""

    def test_network_isolation(self):
        """Verify the sandbox has no outbound or inbound network access."""
        network_probe_code = """
import urllib.request, socket
try:
    urllib.request.urlopen("http://1.1.1.1", timeout=2)
    print("NETWORK_ACCESSIBLE")
except Exception as e:
    print("NETWORK_BLOCKED:", type(e).__name__)
"""
        res = _execute(IMAGE_ALLOWLIST["python"], network_probe_code, "python")
        self.assertIn("NETWORK_BLOCKED", res["output"])
        self.assertNotIn("NETWORK_ACCESSIBLE", res["output"])

    def test_readonly_filesystem(self):
        """Verify the root filesystem and /work are read-only."""
        probe_code = """
try:
    with open("/work/malicious.txt", "w") as f:
        f.write("infiltrate")
    print("WRITE_ALLOWED")
except OSError as e:
    print("WRITE_BLOCKED:", type(e).__name__)
"""
        res = _execute(IMAGE_ALLOWLIST["python"], probe_code, "python")
        self.assertIn("WRITE_BLOCKED", res["output"])
        self.assertNotIn("WRITE_ALLOWED", res["output"])

    def test_secret_environment_isolation(self):
        """Verify host environment variables and secrets are completely isolated from container."""
        # Set a test environment variable in host process
        os.environ["AGENT_API_KEY"] = "super-secret-key-12345"
        probe_code = """
import os
val = os.environ.get("AGENT_API_KEY", "")
val_db = os.environ.get("MONGODB_URI", "")
if val or val_db:
    print("SECRET_LEAKED")
else:
    print("ENV_CLEAN")
"""
        res = _execute(IMAGE_ALLOWLIST["python"], probe_code, "python")
        self.assertIn("ENV_CLEAN", res["output"])
        self.assertNotIn("SECRET_LEAKED", res["output"])

    def test_non_root_execution(self):
        """Verify processes run under unprivileged non-root users."""
        probe_code = """
import os
uid = os.getuid()
print(f"UID:{uid}")
"""
        res = _execute(IMAGE_ALLOWLIST["python"], probe_code, "python")
        self.assertNotIn("UID:0", res["output"], "Container ran as root (UID 0)!")

    def test_infinite_loop_timeout_and_cleanup(self):
        """Verify infinite loops terminate within timeout and destroy the container."""
        infinite_loop = """
import time
while True:
    time.sleep(0.05)
"""
        # Execute with standard timeout
        res = _execute(IMAGE_ALLOWLIST["python"], infinite_loop, "python")
        self.assertEqual(res["status"], "timeout")
        self.assertTrue(res["timed_out"])
        self.assertIn("timeout", res["output"].lower())

        # Verify no orphaned containers remain in docker ps
        ps_res = subprocess.run(
            ["docker", "ps", "-q", "--filter", "name=codepilot-sandbox-"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(ps_res.stdout.strip(), "", "Container was not killed on timeout!")

    def test_excessive_output_truncation(self):
        """Verify that excessive stdout/stderr output is strictly truncated."""
        flood_code = """
for i in range(10000):
    print("FLOOD_LINE_" * 5)
"""
        res = _execute(IMAGE_ALLOWLIST["python"], flood_code, "python")
        self.assertLessEqual(
            len(res["output"]),
            settings.sandbox_output_limit_chars + 100,
            "Output limit was exceeded without truncation!",
        )
        self.assertIn("[Output safely truncated at limit]", res["output"])

    def test_untrusted_image_rejected(self):
        """Verify that requests with images not in the strict allowlist are rejected."""
        res = _execute("malicious-registry.io/evil:v1", "print(1)", "python")
        self.assertEqual(res["status"], "error")
        self.assertIn("Disallowed image", res["stderr"])


if __name__ == "__main__":
    unittest.main()
