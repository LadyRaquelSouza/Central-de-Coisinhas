import subprocess
import sys
import unittest
from unittest.mock import Mock, patch
from central_de_coisinhas.core import Resource, Scope
from central_de_coisinhas.systemd import CommandResult
from central_de_coisinhas.diagnostics import (
    unit_memory, unit_logs, log_arguments, bounded_query, MAX_OUTPUT,
)


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.unit = Resource("systemd", Scope.USER, "example.service")

    def memory(self, value):
        return Mock(return_value=CommandResult(0, "Id=example.service\nLoadState=loaded\nMemoryCurrent=" + value))

    def test_memory_bytes_and_zero(self):
        for value in (0, 4096):
            runner = self.memory(str(value))
            self.assertEqual(unit_memory(self.unit, runner).bytes_used, value)
            self.assertIn("--user", runner.call_args.args[0])

    def test_memory_unavailable(self):
        for value in ("", "[not set]", "18446744073709551615", "-1", "12M"):
            self.assertIsNone(unit_memory(self.unit, self.memory(value)).bytes_used)

    def test_wrong_identity(self):
        runner = Mock(return_value=CommandResult(0, "Id=other.service\nLoadState=loaded\nMemoryCurrent=2"))
        self.assertIsNone(unit_memory(self.unit, runner).bytes_used)

    def test_duplicate_memory(self):
        runner = self.memory("1\nMemoryCurrent=2")
        self.assertIsNone(unit_memory(self.unit, runner).bytes_used)

    def test_log_scopes(self):
        self.assertIn("--user-unit=example.service", log_arguments(self.unit, 10))
        system = Resource("systemd", Scope.SYSTEM, "example.socket")
        self.assertIn("--unit=example.socket", log_arguments(system, 10))
        self.assertIn("--boot", log_arguments(system, 10))

    def test_invalid_limits(self):
        for count in (0, 201, True, "10"):
            with self.assertRaises(ValueError):
                log_arguments(self.unit, count)

    def test_log_limit_and_control_escape(self):
        runner = Mock(return_value=CommandResult(0, "first\nsecond\nthird\x1b[31m"))
        result = unit_logs(self.unit, 2, runner)
        self.assertTrue(result.available)
        self.assertEqual(result.lines, ("second", "third\\u001b[31m"))

    def test_empty_visible_journal(self):
        result = unit_logs(self.unit, runner=Mock(return_value=CommandResult(0, "")))
        self.assertTrue(result.available)
        self.assertEqual(result.lines, ())

    def test_failures(self):
        for error in (FileNotFoundError(), subprocess.TimeoutExpired("synthetic", 10), ValueError()):
            runner = Mock(side_effect=error)
            self.assertFalse(unit_logs(self.unit, runner=runner).available)
            self.assertIsNone(unit_memory(self.unit, runner).bytes_used)

    def test_nonzero_and_oversize(self):
        for result in (CommandResult(1, "synthetic"), CommandResult(0, "x" * (MAX_OUTPUT + 1))):
            self.assertFalse(unit_logs(self.unit, runner=Mock(return_value=result)).available)

    def test_bounded_runner(self):
        # Substitute command preparation only in this test, retaining real
        # subprocess I/O and the output ceiling.
        with patch("central_de_coisinhas.diagnostics.prepare", side_effect=lambda argv: (argv, {})):
            result = bounded_query((sys.executable, "-c", "print('synthetic')"))
            self.assertEqual(result.stdout, "synthetic\n")
            with self.assertRaisesRegex(ValueError, "Diagnostic output exceeds limit"):
                bounded_query((sys.executable, "-c", "print('x' * 300000)"))

    def test_bounded_timeout(self):
        with (patch("central_de_coisinhas.diagnostics.TIMEOUT", 0.1),
              patch("central_de_coisinhas.diagnostics.prepare", side_effect=lambda argv: (argv, {}))):
            with self.assertRaises(subprocess.TimeoutExpired):
                bounded_query((sys.executable, "-c", "import time; time.sleep(5)"))

    def test_bounded_runner_rejects_unapproved_executable(self):
        with patch("central_de_coisinhas.diagnostics.subprocess.Popen") as spawn:
            with self.assertRaisesRegex(ValueError, "Unsupported local command"):
                bounded_query((sys.executable, "-c", "print('synthetic')"))
            spawn.assert_not_called()
