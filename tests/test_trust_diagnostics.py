import unittest
from central_de_coisinhas.key_history import HistoryEvidence, Revocation
from central_de_coisinhas.key_rotation import Rotation
from central_de_coisinhas.key_lifecycle import KeyValidity
from hashlib import sha256
from central_de_coisinhas.anchor_provenance import AnchorReference
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from central_de_coisinhas.contract_signature import Anchor
from central_de_coisinhas.contract_manifest import Manifest, encode, signing_payload
from central_de_coisinhas.contract_trust import identify
from central_de_coisinhas.contract_bundle import prepare
from central_de_coisinhas.contract_selection import SelectionStore, Selection, REQUIRED
from central_de_coisinhas.environment import Environment, Distribution
from central_de_coisinhas.trust_diagnostics import diagnose, TrustDiagnostic, BASELINE
from central_de_coisinhas.core import Resource, Scope, Action, Observation, Runtime, Startup
from central_de_coisinhas.guarded_planning import plan_guarded_action

TODAY = date(2026, 12, 14)
ENV = Environment(Distribution("garuda", ("arch",), None, None, "rolling"),
                  ("kde",), "wayland", True, True, ("pacman",), (), ("garuda-dr460nized",))
ROOT = Path(__file__).resolve().parents[1] / "contracts/candidates"


class TrustDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = SelectionStore({}, Path(self.tmp.name))
        key = Ed25519PrivateKey.generate()
        self.anchors = (Anchor("test-signer", key.public_key().public_bytes(
            Encoding.Raw, PublicFormat.Raw), REQUIRED),)
        records = []
        for name in REQUIRED:
            raw = (ROOT / (name + ".json")).read_bytes()
            manifest = encode(Manifest(identify(raw), "test-signer", TODAY))
            signature = key.sign(signing_payload(manifest))
            record = prepare(raw, manifest, signature, self.anchors, today=TODAY)
            self.store.bundles.import_confirmed(raw, manifest, signature, self.anchors,
                                               record, today=TODAY, confirmed=True)
            records.append(record)
        self.selection = Selection(tuple(records))

    def select(self):
        self.store.select(self.selection, self.anchors, today=TODAY, confirmed=True)

    def test_missing_selection(self):
        report = diagnose(self.store, self.anchors, ENV, today=TODAY)
        self.assertFalse(report.selection_verified)
        self.assertIn("selection-unavailable", report.issues)

    def test_verified_selection_still_blocked(self):
        self.select()
        report = diagnose(self.store, self.anchors, ENV, today=TODAY)
        self.assertTrue(report.selection_verified)
        self.assertIsNotNone(report.composition)
        self.assertFalse(report.safe_for_mutation)
        self.assertTrue(set(BASELINE) <= set(report.issues))

    def test_missing_anchors(self):
        self.select()
        report = diagnose(self.store, (), ENV, today=TODAY)
        self.assertFalse(report.selection_verified)
        self.assertIsNone(report.composition)

    def test_expired_review(self):
        self.select()
        report = diagnose(self.store, self.anchors, ENV, today=TODAY + timedelta(days=31))
        self.assertIn("garuda:local-review-expired", report.issues)
        self.assertFalse(report.safe_for_mutation)

    def test_wrong_environment(self):
        self.select()
        report = diagnose(self.store, self.anchors, replace(ENV, desktops=("gnome",)), today=TODAY)
        self.assertIn("reference-desktop-unverified", report.issues)

    def test_missing_bundle(self):
        self.select()
        record = self.selection.records[0]
        self.store.bundles.path(record.artifact.contract_id, record.artifact.revision).unlink()
        self.assertFalse(diagnose(self.store, self.anchors, ENV, today=TODAY).selection_verified)

    def test_fabricated_diagnostic_cannot_authorize(self):
        obs = Observation(Resource("systemd", Scope.USER, "example.service"),
                          Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))
        plan = plan_guarded_action(obs, Action.STOP, trust_diagnostic=TrustDiagnostic(True, None, ()))
        self.assertFalse(plan.permitted)
        self.assertIn("operational-trust-unestablished", plan.reason)
        self.assertIn("executor-not-available", plan.reason)

    def test_reference_mismatch_blocks_selection(self):
        self.select()
        anchor = self.anchors[0]
        reference = AnchorReference(anchor.signer_id, "0"*64, anchor.contract_ids, TODAY)
        result = diagnose(self.store, self.anchors, ENV, today=TODAY,
                          anchor_references=(reference,))
        self.assertFalse(result.selection_verified)
        self.assertIsNone(result.composition)
        self.assertIn("anchor-fingerprint-mismatch", result.issues)

    def test_matching_reference_retains_all_baseline_gates(self):
        self.select()
        anchor = self.anchors[0]
        reference = AnchorReference(anchor.signer_id, sha256(anchor.public_key).hexdigest(),
                                    anchor.contract_ids, TODAY)
        result = diagnose(self.store, self.anchors, ENV, today=TODAY,
                          anchor_references=(reference,))
        self.assertTrue(result.selection_verified)
        self.assertFalse(result.safe_for_mutation)
        self.assertTrue(set(BASELINE) <= set(result.issues))

    def test_revoked_key_blocks_valid_signed_selection(self):
        self.select()
        anchor = self.anchors[0]
        policy = KeyValidity(anchor.signer_id, sha256(anchor.public_key).hexdigest(),
                             TODAY, TODAY+timedelta(days=1), revoked=True)
        result = diagnose(self.store, self.anchors, ENV, today=TODAY, key_validity=(policy,))
        self.assertFalse(result.selection_verified)
        self.assertIsNone(result.composition)
        self.assertIn("key-revoked", result.issues)

    def test_valid_key_policy_does_not_authorize(self):
        self.select()
        anchor = self.anchors[0]
        policy = KeyValidity(anchor.signer_id, sha256(anchor.public_key).hexdigest(),
                             TODAY, TODAY+timedelta(days=1))
        result = diagnose(self.store, self.anchors, ENV, today=TODAY, key_validity=(policy,))
        self.assertTrue(result.selection_verified)
        self.assertFalse(result.safe_for_mutation)
        self.assertTrue(set(BASELINE) <= set(result.issues))
        expired = diagnose(self.store, self.anchors, ENV, today=TODAY+timedelta(days=1),
                           key_validity=(policy,))
        self.assertFalse(expired.selection_verified)
        self.assertIn("key-expired", expired.issues)

    def test_history_binding(self):
        self.select()
        anchor = self.anchors[0]
        policy = KeyValidity(anchor.signer_id, sha256(anchor.public_key).hexdigest(),
                             TODAY, TODAY+timedelta(days=2))
        old = replace(policy, key_sha256="0"*64, valid_from=TODAY-timedelta(days=1))
        events = (Revocation(old), Rotation(replace(old, revoked=True), policy))
        evidence = HistoryEvidence(old, events[:1], events)
        result = diagnose(self.store, self.anchors, ENV, today=TODAY,
                          key_validity=(policy,), key_histories=(evidence,))
        self.assertTrue(result.selection_verified)
        self.assertFalse(result.safe_for_mutation)
        for histories in ((), (replace(evidence, proposed=()),),
                          (HistoryEvidence(policy, (), (Revocation(policy),)),),
                          (evidence, evidence)):
            with self.subTest(histories=histories):
                result = diagnose(self.store, self.anchors, ENV, today=TODAY,
                                  key_validity=(policy,), key_histories=histories)
                self.assertFalse(result.selection_verified)
                self.assertIn("key-history-binding-failed", result.issues)

    def test_history_without_policy_rejected(self):
        self.select()
        anchor = self.anchors[0]
        policy = KeyValidity(anchor.signer_id, sha256(anchor.public_key).hexdigest(),
                             TODAY, TODAY+timedelta(days=2))
        result = diagnose(self.store, self.anchors, ENV, today=TODAY,
                          key_histories=(HistoryEvidence(policy, (), ()),))
        self.assertFalse(result.selection_verified)
        self.assertIn("key-history-binding-failed", result.issues)
