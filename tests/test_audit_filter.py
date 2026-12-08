import unittest
from central_de_coisinhas.audit_filter import filter_report


class AuditFilterTests(unittest.TestCase):
    def setUp(self):
        self.report = {"schema_version": 1, "classification": "private-local-audit",
            "environment": {"distribution": {"identifier": "garuda", "variant": "private"}},
            "installed_packages": ["example-core", "private-package"],
            "units": [{"scope": "system", "name": "example.service", "active_state": "active"},
                      {"scope": "user", "name": "private.service"}],
            "autostart": [{"identifier": "example.desktop", "user_override": False},
                          {"identifier": "private.desktop", "user_override": True}],
            "issues": ["private-gap"], "relations": ["private-relation"]}
        self.selection = {"packages": ["example-core"], "units": ["system:example.service"],
                          "autostart": ["example.desktop"], "distribution": True}

    def test_positive_selection(self):
        result = filter_report(self.report, self.selection)
        self.assertEqual(result["packages_observed"], ["example-core"])
        self.assertEqual(result["units_observed"], ["system:example.service"])
        self.assertEqual(result["global_autostart_observed"], ["example.desktop"])
        self.assertEqual(result["distribution_id"], "garuda")
        self.assertNotIn("private", str(result))
        self.assertNotIn("active_state", str(result))

    def test_empty_selection(self):
        result = filter_report(self.report, {"packages": [], "units": [], "autostart": [], "distribution": False})
        self.assertNotIn("distribution_id", result)
        self.assertEqual(result["packages_observed"], [])
        self.assertEqual(result["units_observed"], [])

    def test_absent_and_user_override_not_exported(self):
        self.selection["packages"].append("missing")
        self.selection["autostart"].append("private.desktop")
        result = filter_report(self.report, self.selection)
        self.assertEqual(result["packages_observed"], ["example-core"])
        self.assertEqual(result["global_autostart_observed"], ["example.desktop"])

    def test_invalid_selections(self):
        for value in ("*", "../private", "example core"):
            self.selection["packages"] = [value]
            with self.assertRaises(ValueError):
                filter_report(self.report, self.selection)

    def test_duplicate_and_unknown_fields(self):
        self.selection["packages"] *= 2
        with self.assertRaises(ValueError):
            filter_report(self.report, self.selection)
        self.selection["packages"] = []
        self.selection["publish"] = True
        with self.assertRaises(ValueError):
            filter_report(self.report, self.selection)

    def test_not_contract(self):
        self.report["classification"] = "public-contract"
        with self.assertRaises(ValueError):
            filter_report(self.report, self.selection)
