from dataclasses import replace
from pathlib import Path
import unittest
from central_de_coisinhas.contracts import decode_contract
from central_de_coisinhas.contract_layers import compose
from central_de_coisinhas.layer_coverage import check_reference_layers
from central_de_coisinhas.environment import Distribution, Environment

ROOT = Path(__file__).resolve().parents[1] / "contracts" / "candidates"


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.layers = tuple(decode_contract((ROOT / (name + ".json")).read_bytes())
                            for name in ("garuda", "garuda-kde", "garuda-dr460nized"))
        self.env = Environment(Distribution("garuda", (), None, None, "rolling"),
                               ("kde",), "wayland", True, True, ("pacman",), (),
                               ("garuda-dr460nized",))

    def check(self, env=None, layers=None):
        env = self.env if env is None else env
        layers = self.layers if layers is None else layers
        return check_reference_layers(env, compose(layers[0], layers[1:], env))

    def test_all_required_not_authorization(self):
        result = self.check()
        self.assertTrue(result.complete)
        self.assertFalse(result.safe_for_mutation)

    def test_missing_overlays(self):
        result = self.check(layers=self.layers[:1])
        self.assertIn("missing-layer:garuda-kde", result.issues)
        self.assertIn("missing-layer:garuda-dr460nized", result.issues)
        self.assertFalse(result.complete)

    def test_missing_evidence_never_waives_layer(self):
        result = self.check(replace(self.env, edition_evidence=()), self.layers[:2])
        self.assertIn("reference-settings-unverified", result.issues)
        self.assertIn("missing-layer:garuda-dr460nized", result.issues)

    def test_wrong_base(self):
        result = self.check(layers=(self.layers[1], self.layers[0], self.layers[2]))
        self.assertIn("reference-base-missing", result.issues)

    def test_unknown_session_and_desktop(self):
        for env in (replace(self.env, desktops=()), replace(self.env, desktops=("kde", "gnome")),
                    replace(self.env, session_type="tty"), replace(self.env, session_type=None)):
            self.assertFalse(self.check(env).complete)

    def test_foreign_platform(self):
        self.assertFalse(self.check(replace(self.env, distribution=Distribution("arch", (), None, None))).complete)

    def test_incompatible_layer(self):
        self.assertFalse(self.check(layers=(*self.layers[:2], replace(self.layers[2], builds=("other",)))).complete)

    def test_rechecks_current_environment(self):
        composition = compose(self.layers[0], self.layers[1:], self.env)
        env = replace(self.env, distribution=replace(self.env.distribution, build="other"))
        self.assertFalse(check_reference_layers(env, composition).complete)

    def test_capabilities_and_issues(self):
        for env in (replace(self.env, systemd_user=False), replace(self.env, package_tools=()),
                    replace(self.env, issues=("synthetic-error",))):
            self.assertFalse(self.check(env).complete)
