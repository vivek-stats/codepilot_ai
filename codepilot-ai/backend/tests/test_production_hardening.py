import json
import logging
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from starlette.testclient import TestClient

from app.main import app
from app.config import settings, validate_production_configuration
from app.crypto import encrypt_secret, decrypt_secret, mask_secret, derive_fernet_key
from app.logging_config import CredentialRedactingFilter
from app.store import (
    save_run,
    list_runs,
    save_leetcode_config,
    get_leetcode_config,
    save_github_config,
    get_github_config,
    save_user_preferences,
    get_user_preferences,
    _atomic_write_json,
    _read_json_file,
    _get_data_dir,
)


class TestCryptoAndCredentialEncryption(unittest.TestCase):
    def test_encrypt_and_decrypt_roundtrip(self):
        sample_secret = "ghp_TestSecretToken1234567890abcdef"
        encrypted = encrypt_secret(sample_secret)
        self.assertTrue(encrypted.startswith("enc:v1:"))
        self.assertNotIn(sample_secret, encrypted)

        decrypted = decrypt_secret(encrypted)
        self.assertEqual(decrypted, sample_secret)

    def test_legacy_plaintext_backward_compatibility(self):
        legacy_plaintext = "legacy_unencrypted_session_cookie"
        # Decrypting plaintext without enc:v1: must return plaintext as-is without raising error
        decrypted = decrypt_secret(legacy_plaintext)
        self.assertEqual(decrypted, legacy_plaintext)

    def test_empty_and_none_handling(self):
        self.assertEqual(encrypt_secret(""), "")
        self.assertEqual(encrypt_secret(None), "")
        self.assertEqual(decrypt_secret(""), "")
        self.assertEqual(decrypt_secret(None), "")

    def test_mask_secret(self):
        token = "ghp_1234567890abcdef"
        masked = mask_secret(token, visible_end_chars=4)
        self.assertTrue(masked.endswith("cdef"))
        self.assertNotIn("1234567890", masked)


class TestLoggingRedaction(unittest.TestCase):
    def test_redact_github_tokens(self):
        msg = "Connecting to repository with token ghp_abc123456789012345678901234567890123"
        redacted = CredentialRedactingFilter.redact(msg)
        self.assertNotIn("ghp_abc1234567890", redacted)
        self.assertIn("ghp_[REDACTED]", redacted)

    def test_redact_leetcode_session_cookies(self):
        msg = "Sending cookie LEETCODE_SESSION=secret_cookie_val_123; path=/"
        redacted = CredentialRedactingFilter.redact(msg)
        self.assertNotIn("secret_cookie_val_123", redacted)
        self.assertIn("LEETCODE_SESSION=[REDACTED]", redacted)

    def test_redact_encrypted_strings(self):
        msg = "Loaded stored state enc:v1:gAAAAABabcdef1234567=="
        redacted = CredentialRedactingFilter.redact(msg)
        self.assertNotIn("gAAAAABabcdef", redacted)
        self.assertIn("enc:v1:[REDACTED]", redacted)


class TestPersistentJsonStore(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp(prefix="codepilot-test-store-")
        self.orig_data_dir = settings.data_dir
        settings.data_dir = self.test_dir

    def tearDown(self):
        settings.data_dir = self.orig_data_dir
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_atomic_write_and_read(self):
        test_data = {"key": "value", "items": [1, 2, 3]}
        _atomic_write_json("test_file.json", test_data)

        # Confirm file physically exists on disk
        target_file = Path(self.test_dir) / "test_file.json"
        self.assertTrue(target_file.exists())

        loaded = _read_json_file("test_file.json", {})
        self.assertEqual(loaded, test_data)

    def test_credentials_encrypted_on_disk(self):
        raw_session = "my_secret_leetcode_session_cookie"
        raw_csrf = "my_secret_csrf_token"

        save_leetcode_config({
            "session": raw_session,
            "csrftoken": raw_csrf,
            "username": "coder_pro",
        })

        # Inspect raw JSON file on disk directly
        lc_file = Path(self.test_dir) / "leetcode_config.json"
        self.assertTrue(lc_file.exists())
        raw_disk_content = lc_file.read_text(encoding="utf-8")

        # Plaintext must NOT appear on disk
        self.assertNotIn(raw_session, raw_disk_content)
        self.assertNotIn(raw_csrf, raw_disk_content)
        self.assertIn("enc:v1:", raw_disk_content)

        # Internal retrieval must transparently decrypt
        retrieved = get_leetcode_config()
        self.assertEqual(retrieved["session"], raw_session)
        self.assertEqual(retrieved["csrftoken"], raw_csrf)
        self.assertEqual(retrieved["username"], "coder_pro")

    def test_preferences_persist_to_disk(self):
        save_user_preferences({
            "selection_mode": "weak_topics_first",
            "daily_goal": 3,
        })
        pref_file = Path(self.test_dir) / "preferences.json"
        self.assertTrue(pref_file.exists())

        retrieved = get_user_preferences()
        self.assertEqual(retrieved["selection_mode"], "weak_topics_first")
        self.assertEqual(retrieved["daily_goal"], 3)


class TestProductionReadinessEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_stage_6(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["stage"], 6)
        self.assertIn("storage", data)
        self.assertIn("time", data)

    def test_ready_endpoint(self):
        resp = self.client.get("/ready")
        self.assertIn(resp.status_code, (200, 503))
        data = resp.json()
        self.assertIn("storage", data)
        self.assertIn("docker", data)
        self.assertIn("llm", data)
        self.assertIn("scheduler", data)
        self.assertEqual(data["storage"]["status"], "ok")

    def test_diagnostics_endpoint_no_secret_leakage(self):
        resp = self.client.get("/api/diagnostics")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["stage"], 6)
        self.assertIn("docker_sandbox", data)
        self.assertIn("llm_service", data)
        self.assertIn("scheduler", data)

        # Verify no token or cookie in status
        gh = data.get("github", {})
        self.assertNotIn("token", gh)
        lc = data.get("leetcode", {})
        self.assertNotIn("session", lc)
        self.assertNotIn("csrftoken", lc)


class TestSecurityAndLimits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_request_size_limiting(self):
        # Create a payload exceeding 2MB
        huge_payload = {"data": "x" * (2 * 1024 * 1024 + 1000)}
        headers = {"Content-Length": str(len(json.dumps(huge_payload)))}
        resp = self.client.post("/api/run", json=huge_payload, headers=headers)
        self.assertEqual(resp.status_code, 413)
        self.assertIn("too large", resp.json()["detail"].lower())


class TestConfigurationValidation(unittest.TestCase):
    def test_config_validation_warnings(self):
        orig_env = settings.app_env
        orig_key = settings.agent_api_key
        try:
            settings.app_env = "production"
            settings.agent_api_key = "change-me-for-production"
            warnings = validate_production_configuration()
            self.assertTrue(any("AGENT_API_KEY" in w for w in warnings))
        finally:
            settings.app_env = orig_env
            settings.agent_api_key = orig_key


class TestBackupAndRestore(unittest.TestCase):
    def setUp(self):
        self.temp_root = tempfile.mkdtemp(prefix="codepilot-test-backup-")
        self.data_dir = Path(self.temp_root) / "data"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.backup_dir = Path(self.temp_root) / "backups"
        self.backup_dir.mkdir(parents=True, exist_ok=True)

        # Create sample data files
        (self.data_dir / "runs.json").write_text('[{"id": "run-1", "status": "validated"}]', encoding="utf-8")
        (self.data_dir / "preferences.json").write_text('{"selection_mode": "balanced"}', encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.temp_root, ignore_errors=True)

    def test_backup_and_restore_cycle(self):
        import sys
        scripts_dir = Path(__file__).resolve().parent.parent.parent / "scripts"
        if str(scripts_dir) not in sys.path:
            sys.path.insert(0, str(scripts_dir))

        from backup_data import backup_data
        from restore_data import restore_data

        # 1. Create backup archive
        archive = backup_data(self.data_dir, self.backup_dir)
        self.assertTrue(archive.exists())
        self.assertTrue(archive.name.endswith(".tar.gz"))

        # 2. Modify original files
        (self.data_dir / "runs.json").write_text('[{"id": "corrupted"}]', encoding="utf-8")

        # 3. Restore from backup
        restore_success = restore_data(archive, self.data_dir)
        self.assertTrue(restore_success)

        # 4. Confirm restored content matches original
        restored_runs = json.loads((self.data_dir / "runs.json").read_text(encoding="utf-8"))
        self.assertEqual(len(restored_runs), 1)
        self.assertEqual(restored_runs[0]["id"], "run-1")


if __name__ == "__main__":
    unittest.main()
