import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from central_de_coisinhas.contract_trust import Artifact
from central_de_coisinhas.contract_bundle import BundleReview
from central_de_coisinhas.contract_selection import (
    REQUIRED, Selection, SelectionStore, advance, encode, decode)

TODAY = date(2026, 12, 14)


def selection(revision=2):
    return Selection(tuple(BundleReview(Artifact(name, revision, 2, "a" * 64),
        "b" * 64, "c" * 64, "d" * 64, "test-signer", TODAY) for name in REQUIRED))


class SelectionTests(unittest.TestCase):
    def test_initial_selection(self):
        first = selection()
        self.assertEqual(advance((), first), (first,))
        self.assertFalse(first.safe_for_mutation)

    def test_upgrade(self):
        self.assertEqual(advance((selection(),), selection(3)), (selection(), selection(3)))

    def test_downgrade(self):
        with self.assertRaises(ValueError):
            advance((selection(3),), selection())

    def test_same_revision_changed_binding(self):
        first = selection()
        changed = Selection((replace(first.records[0], key_sha256="e" * 64), *first.records[1:]))
        with self.assertRaises(ValueError):
            advance((first,), changed)

    def test_idempotence(self):
        first = selection()
        self.assertEqual(advance((first,), first), (first,))

    def test_required_layers(self):
        for records in (selection().records[:2], tuple(reversed(selection().records))):
            with self.assertRaises(ValueError):
                Selection(records)

    def test_roundtrip(self):
        history = (selection(), selection(3))
        self.assertEqual(decode(encode(history)), history)

    def test_corrupt_history(self):
        with self.assertRaises(ValueError):
            decode(b'{"version":1,"version":1,"events":[]}')
        with self.assertRaises(ValueError):
            encode((selection(3), selection()))

    def test_store_revalidates_and_persists(self):
        with TemporaryDirectory() as tmp:
            store = SelectionStore({}, Path(tmp))
            first, second = selection(), selection(3)
            records = { (r.artifact.contract_id, r.artifact.revision): r
                        for s in (first, second) for r in s.records }
            with patch.object(store.bundles, "load_reviewed",
                              side_effect=lambda name, rev, anchors, today: records[name, rev]):
                store.select(first, (), today=TODAY, confirmed=True)
                store.select(second, (), today=TODAY, confirmed=True)
                self.assertEqual(store.current((), today=TODAY), second)
                self.assertEqual(SelectionStore({}, Path(tmp)).load(), (first, second))
                with self.assertRaises(ValueError):
                    store.select(first, (), today=TODAY, confirmed=True)

    def test_store_no_confirmation(self):
        with TemporaryDirectory() as tmp:
            store = SelectionStore({}, Path(tmp))
            with self.assertRaises(ValueError):
                store.select(selection(), (), today=TODAY)
            self.assertFalse(store.path.exists())

    def test_store_missing_bundle(self):
        with TemporaryDirectory() as tmp:
            store = SelectionStore({}, Path(tmp))
            with self.assertRaises(FileNotFoundError):
                store.select(selection(), (), today=TODAY, confirmed=True)
            self.assertFalse(store.path.exists())

    def test_store_changed_bundle(self):
        with TemporaryDirectory() as tmp:
            store = SelectionStore({}, Path(tmp))
            first = selection()
            with patch.object(store.bundles, "load_reviewed", return_value=replace(
                    first.records[0], signature_sha256="e" * 64)):
                with self.assertRaises(ValueError):
                    store.select(first, (), today=TODAY, confirmed=True)
            self.assertFalse(store.path.exists())
