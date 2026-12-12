import json
import unittest
from pathlib import Path
from central_de_coisinhas.contracts import decode_contract


class ReferenceCandidateTests(unittest.TestCase):
    def test_candidates_decode_and_are_restrictive_only(self):
        root = Path(__file__).resolve().parents[1] / "contracts" / "candidates"
        for name in ("garuda", "garuda-kde", "garuda-dr460nized"):
            with self.subTest(name=name):
                contract = decode_contract((root / (name + ".json")).read_bytes())
                self.assertEqual(contract.contract_id, name)
                self.assertEqual(contract.distribution_id, "garuda")
                self.assertEqual(contract.schema_version, 3 if name == "garuda-kde" else 2)
                self.assertTrue(contract.provenance)
                self.assertEqual(contract.dependencies, ())

    def test_kde_preventive_coverage(self):
        from central_de_coisinhas.core import Resource, Scope
        root = Path(__file__).resolve().parents[1] / "contracts" / "candidates"
        contract = decode_contract((root / "garuda-kde.json").read_bytes())
        resources = {p.resource for p in contract.protections}
        expected = (
            Resource("systemd", Scope.SYSTEM, "plasmalogin.service"),
            Resource("systemd", Scope.SYSTEM, "sddm.service"),
            Resource("systemd", Scope.USER, "plasma-login.service"),
            Resource("systemd", Scope.USER, "plasma-login-kwin_wayland.service"),
            Resource("systemd", Scope.USER, "plasma-ksmserver.service"),
            Resource("systemd", Scope.USER, "plasma-plasmashell.service"),
            Resource("xdg", Scope.USER, "org.kde.plasmashell.desktop"),
            Resource("xdg", Scope.USER, "org.kde.plasma-fallback-session-restore.desktop"),
        )
        self.assertTrue(set(expected) <= resources)
        self.assertEqual(contract.revision, 2)

    def test_garuda_maintenance_protections(self):
        from central_de_coisinhas.core import Resource, Scope
        root = Path(__file__).resolve().parents[1] / "contracts" / "candidates"
        contract = decode_contract((root / "garuda.json").read_bytes())
        resources = {p.resource for p in contract.protections}
        for name in ("garuda-pacman-lock.service", "garuda-pacman-snapshot-reject.service"):
            self.assertIn(Resource("systemd", Scope.SYSTEM, name), resources)
            self.assertTrue(any(url.endswith("/" + name) and revision ==
                                "fe57834ca611505ac005647ff4da1bc5ff050ed5"
                                for url, revision in contract.provenance))
        self.assertEqual(contract.revision, 2)

    def test_profile_evidence_is_not_contract_authority(self):
        root = Path(__file__).resolve().parents[1] / "contracts"
        raw = (root / "research/dr460nized-profile.json").read_bytes()
        data = json.loads(raw)
        self.assertEqual(data["classification"], "reference-profile-evidence-not-authority")
        self.assertEqual(data["root"]["build_tokens"], ["KERNEL", "KERNEL-headers"])
        self.assertNotIn("bluetooth-support", data["desktop_common"]["packages"])
        self.assertIn("bluetooth-support", data["desktop_common"]["conditional"]["extra"])
        with self.assertRaises(ValueError):
            decode_contract(raw)

    def test_edition_profile_protections_and_provenance(self):
        from central_de_coisinhas.core import Resource, Scope
        root = Path(__file__).resolve().parents[1] / "contracts"
        contract = decode_contract((root / "candidates/garuda-dr460nized.json").read_bytes())
        self.assertEqual(contract.revision, 2)
        self.assertEqual(contract.native_packages, ("garuda-dr460nized",))
        self.assertEqual({p.resource for p in contract.protections}, {
            Resource("systemd", Scope.SYSTEM, "NetworkManager.service"),
            Resource("systemd", Scope.SYSTEM, "systemd-oomd.service"),
        })
        self.assertTrue(any(url.endswith("/profile.conf") and revision ==
                            "760f824c1c8b1971112eeb6268762190eaa8e07c"
                            for url, revision in contract.provenance))
