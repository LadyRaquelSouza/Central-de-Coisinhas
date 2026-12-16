import unittest
from dataclasses import replace
from datetime import date, timedelta
from central_de_coisinhas.key_lifecycle import KeyValidity
from central_de_coisinhas.key_rotation import Rotation
from central_de_coisinhas.key_history import Revocation, replay, extend

D = date(2026, 12, 15)
A = KeyValidity("example", "a"*64, D, D+timedelta(days=10))
B = KeyValidity("example", "b"*64, D+timedelta(days=1), D+timedelta(days=11))
C = KeyValidity("example", "c"*64, D+timedelta(days=2), D+timedelta(days=12))


class KeyHistoryTests(unittest.TestCase):
    def test_revocation_then_rotation(self):
        revoked = replace(A, revoked=True)
        events = (Revocation(A), Rotation(revoked, B))
        self.assertEqual(replay(A, events), B)
        self.assertTrue(replay(A, events[:1]).revoked)

    def test_revocation_cannot_be_skipped(self):
        with self.assertRaises(ValueError):
            replay(A, (Revocation(A), Rotation(A, B)))

    def test_truncation_and_rewrite(self):
        old = (Revocation(A),)
        for proposed in ((), (Rotation(A, B),)):
            with self.assertRaisesRegex(ValueError, "regression"):
                extend(A, old, proposed)

    def test_extension(self):
        old = (Rotation(A, B),)
        self.assertEqual(extend(A, old, old), B)
        self.assertEqual(extend(A, old, (*old, Revocation(B))), replace(B, revoked=True))

    def test_retired_key_cannot_return(self):
        with self.assertRaisesRegex(ValueError, "Retired"):
            replay(A, (Rotation(A, B), Rotation(B, replace(C, key_sha256=A.key_sha256))))

    def test_invalid_history(self):
        for events in ([], (None,), (Revocation(A),)*513, (Revocation(A), Revocation(A))):
            with self.assertRaises(ValueError):
                replay(A, events)
        with self.assertRaises(ValueError):
            Revocation(replace(A, revoked=True))
