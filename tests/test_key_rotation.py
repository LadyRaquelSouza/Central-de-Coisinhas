import unittest
from datetime import date, timedelta
from dataclasses import replace
from central_de_coisinhas.key_lifecycle import KeyValidity
from central_de_coisinhas.key_rotation import Rotation, advance

D = date(2026, 12, 15)
A = KeyValidity("example", "a"*64, D, D+timedelta(days=10), True)
B = KeyValidity("example", "b"*64, D+timedelta(days=1), D+timedelta(days=11))
C = KeyValidity("example", "c"*64, D+timedelta(days=2), D+timedelta(days=12))


class RotationTests(unittest.TestCase):
    def test_continuity(self):
        first = Rotation(A, B)
        second = Rotation(B, C)
        self.assertEqual(advance(advance((), first), second), (first, second))
        self.assertFalse(second.safe_for_mutation)

    def test_retired_key_reuse(self):
        with self.assertRaisesRegex(ValueError, "Retired"):
            advance((Rotation(A, B),), Rotation(B, replace(C, key_sha256=A.key_sha256)))

    def test_discontinuous_history(self):
        with self.assertRaisesRegex(ValueError, "continuity"):
            advance((Rotation(A, B),), Rotation(replace(B, revoked=True), C))

    def test_invalid_transitions(self):
        for replacement in (replace(B, signer_id="other"), replace(B, revoked=True),
                            replace(B, key_sha256=A.key_sha256), replace(B, valid_from=D)):
            with self.assertRaises(ValueError):
                Rotation(A, replacement)

    def test_invalid_history(self):
        for history in ([], (None,), (Rotation(A, B),)*512):
            with self.assertRaises(ValueError):
                advance(history, Rotation(B, C))
