import contextlib
import io
import unittest
from unittest.mock import patch
from central_de_coisinhas import __version__
from central_de_coisinhas.__main__ import main

class FoundationTests(unittest.TestCase):
    def test_help_is_read_only(self):
        output = io.StringIO()
        with patch("subprocess.Popen", side_effect=AssertionError("No process execution")), contextlib.redirect_stdout(output):
            self.assertEqual(main([]), 0)
        self.assertIn("usage:", output.getvalue())

    def test_version(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as exc:
                main(["--version"])
        self.assertEqual(exc.exception.code, 0)
        self.assertEqual(output.getvalue().strip(), __version__)

    def test_unknown_action_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as exc:
                main(["start", "example.service"])
        self.assertEqual(exc.exception.code, 2)
