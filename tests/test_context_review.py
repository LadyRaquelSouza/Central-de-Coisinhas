import unittest
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from itertools import repeat
from central_de_coisinhas.contracts import decode_contract
from central_de_coisinhas.contract_layers import compose
from central_de_coisinhas.environment import Distribution, Environment
from central_de_coisinhas.context_review import review_context, MAX_REVIEW_AGE_DAYS

ROOT = Path(__file__).resolve().parents[1] / "contracts/candidates"


class ContextReviewTests(unittest.TestCase):
    def setUp(self):
        self.layers = tuple(decode_contract((ROOT / (name + ".json")).read_bytes())
                            for name in ("garuda", "garuda-kde", "garuda-dr460nized"))
        self.env = Environment(Distribution("garuda", (), None, None, "rolling"),
                               ("kde",), "wayland", True, True, ("pacman",), (),
                               ("garuda-dr460nized",))
        self.today = date(2026, 12, 11)
        self.composition = compose(self.layers[0], self.layers[1:], self.env)

    def review(self, composition=None, env=None, today=None):
        return review_context(self.env if env is None else env,
                              self.composition if composition is None else composition,
                              today=self.today if today is None else today)

    def test_recent_structural_review_not_trust(self):
        result = self.review()
        self.assertTrue(result.structurally_reviewed)
        self.assertFalse(result.safe_for_mutation)

    def test_expired_and_future(self):
        self.assertIn("garuda:review-expired", self.review(today=self.today + timedelta(days=31)).issues)
        self.assertIn("garuda:review-date-future", self.review(today=self.today - timedelta(days=2)).issues)

    def test_age_boundary(self):
        oldest = min(c.reviewed_on for c in self.layers)
        self.assertTrue(self.review(today=oldest + timedelta(days=MAX_REVIEW_AGE_DAYS)).structurally_reviewed)
        self.assertFalse(self.review(today=oldest + timedelta(days=MAX_REVIEW_AGE_DAYS + 1)).structurally_reviewed)

    def test_cached_protections_cannot_disappear(self):
        result = self.review(replace(self.composition, protections=()))
        self.assertIn("composition-drift:protections", result.issues)

    def test_missing_layer_and_current_environment(self):
        self.assertIn("missing-layer:garuda-kde", self.review(compose(self.layers[0], (), self.env)).issues)
        self.assertFalse(self.review(env=replace(self.env, session_type=None)).structurally_reviewed)

    def test_missing_provenance_and_date(self):
        layers = (replace(self.layers[0], provenance=(), reviewed_on=None), *self.layers[1:])
        result = self.review(compose(layers[0], layers[1:], self.env))
        self.assertIn("garuda:review-date-unavailable", result.issues)
        self.assertIn("garuda:provenance-unavailable", result.issues)

    def test_unbounded_overlay_rejected(self):
        with self.assertRaises(ValueError):
            compose(self.layers[0], repeat(self.layers[1]), self.env)

    def test_empty_composition_rejected(self):
        self.assertIn("invalid-layer-set", self.review(replace(self.composition, contracts=())).issues)
