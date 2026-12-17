import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from central_de_coisinhas.contract_review_snapshot import snapshot
from central_de_coisinhas.contract_review_decision import confirm, corresponds

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()
TODAY = date(2026, 12, 17)


class EditorialTests(unittest.TestCase):
    def make(self, **changes):
        args = dict(reviewed=snapshot(RAW, today=TODAY), decision="defer",
                    reviewer="Test reviewer", decided_on=TODAY,
                    justification="Further evidence needed", today=TODAY)
        args.update(changes)
        return confirm(RAW, **args)

    def test_explicit_decisions(self):
        for decision in ("reject", "defer"):
            record = self.make(decision=decision)
            self.assertTrue(corresponds(record, RAW, today=TODAY))
            self.assertFalse(record.authenticated)
            self.assertFalse(record.safe_for_mutation)

    def test_unavailable_decisions(self):
        for decision in (None, "", "recommend-for-signing", "approve", "cancel"):
            with self.assertRaises(ValueError):
                self.make(decision=decision)

    def test_stale_snapshot(self):
        with self.assertRaises(ValueError):
            self.make(reviewed=snapshot(RAW+b" ", today=TODAY))
        with self.assertRaises(ValueError):
            self.make(reviewed=replace(snapshot(RAW, today=TODAY), canonical=b"{}"))

    def test_changed_inputs(self):
        record = self.make()
        self.assertFalse(corresponds(record, RAW+b" ", today=TODAY))
        self.assertFalse(corresponds(record, RAW, today=date(2026, 12, 18)))
        self.assertFalse(corresponds(record, RAW, today=TODAY, baseline_raw=RAW))
        self.assertFalse(corresponds(record, RAW, today=TODAY,
                                     evidence=(("https://example.org/a", "claim", b"x"),)))

    def test_changed_record(self):
        record = self.make()
        for modified in (replace(record, justification="Other"),
                         replace(record, reviewer="Other"),
                         replace(record, decision="reject"),
                         replace(record, schema=2),
                         replace(record, sha256="0"*64)):
            self.assertFalse(corresponds(modified, RAW, today=TODAY))

    def test_invalid_metadata(self):
        for kwargs in ({"reviewer": ""}, {"justification": " "},
                       {"justification": "x"*2049}, {"decided_on": "2026-12-17"}):
            with self.assertRaises(ValueError):
                self.make(**kwargs)

    def test_new_decision_new_digest(self):
        self.assertNotEqual(self.make().sha256, self.make(decision="reject").sha256)
        self.assertEqual(self.make(), self.make())
