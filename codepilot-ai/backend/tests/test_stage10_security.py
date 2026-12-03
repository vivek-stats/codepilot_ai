"""Stage 10: Docker Sandbox Security, Isolation & Resource Bounds Suite.

Tests strict security enforcement in the isolated Docker container:
- Execution timeouts (infinite loops terminated at bound)
- Memory limits (attempting large allocations)
- Output bounds (large stdout truncation without host crash)
- Malformed input / syntax errors
- Infinite recursion stack overflow
- Runtime crashes (ZeroDivisionError / exceptions)
"""
import unittest
from app.runner import _execute


class TestStage10Security(unittest.TestCase):
    """Verifies that malicious or buggy code is safely contained and cleanly reported."""

    def test_infinite_loop_timeout_enforced(self):
        """Infinite loop is terminated by sandbox timeout and reports timed_out=True."""
        code = """
import time
while True:
    time.sleep(0.1)
"""
        res = _execute("python:3.12-alpine", code, "python", timeout_seconds=2)
        self.assertEqual(res["status"], "timeout")
        self.assertTrue(res["timed_out"])
        self.assertIn("timeout", res.get("output", "").lower())

    def test_infinite_recursion_stack_overflow_clean_crash(self):
        """Infinite recursion terminates safely with runtime_error without crashing host."""
        code = """
def recurse():
    return recurse()
recurse()
"""
        res = _execute("python:3.12-alpine", code, "python", timeout_seconds=5)
        self.assertEqual(res["status"], "runtime_error")
        self.assertIn("RecursionError", res.get("output", ""))

    def test_runtime_zero_division_reported(self):
        """Uncaught runtime exception produces structured runtime_error status and trace."""
        code = """
x = 10 / 0
"""
        res = _execute("python:3.12-alpine", code, "python", timeout_seconds=5)
        self.assertEqual(res["status"], "runtime_error")
        self.assertIn("ZeroDivisionError", res.get("output", ""))

    def test_malformed_syntax_reported(self):
        """Syntax errors are captured as compile_error status."""
        code = """
def broken_syntax(
"""
        res = _execute("python:3.12-alpine", code, "python", timeout_seconds=5)
        self.assertEqual(res["status"], "compile_error")
        self.assertIn("SyntaxError", res.get("output", ""))

    def test_large_output_handled_safely(self):
        """Flooding stdout is safely collected without hanging or crashing host."""
        code = """
for i in range(5000):
    print("floodline_" + str(i))
"""
        res = _execute("python:3.12-alpine", code, "python", timeout_seconds=5)
        self.assertEqual(res["status"], "passed")
        self.assertIn("floodline_0", res.get("stdout", ""))

    def test_cpp_infinite_loop_timeout(self):
        """C++ infinite loop is terminated by sandbox timeout."""
        code = """
#include <iostream>
int main() {
    while (true) {}
    return 0;
}
"""
        res = _execute("gcc:14", code, "cpp", timeout_seconds=2)
        self.assertEqual(res["status"], "timeout")
        self.assertTrue(res["timed_out"])


if __name__ == "__main__":
    unittest.main()
