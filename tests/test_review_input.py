import os
import tempfile
import unittest
from pathlib import Path
from central_de_coisinhas.review_input import capture


class CaptureTests(unittest.TestCase):
    def test_exact_limit_and_oversize(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "candidate"
            p.write_bytes(b"abc")
            self.assertEqual(capture(p, 3), b"abc")
            with self.assertRaises(ValueError):
                capture(p, 2)

    def test_special_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = root / "candidate"
            p.write_bytes(b"x")
            link = root / "link"
            link.symlink_to(p)
            fifo = root / "fifo"
            os.mkfifo(fifo)
            for target in (root, link, fifo):
                with self.subTest(target=target.name), self.assertRaises(ValueError):
                    capture(target, 10)

    def test_invalid_limit_and_missing(self):
        for limit in (0, True, -1, 8388609):
            with self.assertRaises(ValueError):
                capture("unused", limit)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                capture(Path(tmp) / "missing", 10)
