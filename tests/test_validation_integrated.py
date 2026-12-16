import unittest
from central_de_coisinhas.validation_integrated import checks_for, collect, TARGET


class IntegratedValidationTests(unittest.TestCase):
    def test_summary_checks(self):
        report = {"identity_consistent": True,
                  "target": {"scope": TARGET.scope.value, "name": TARGET.name},
                  "coverage": [{"source": source, "selected": count,
                                "status": "partial", "explicit_failures": 0}
                               for source, count in (("tcp", 2), ("unix", 1),
                                   ("membership", 1), ("units", 1), ("dbus", 1))],
                  "safe_for_mutation": False, "operation_status": "blocked",
                  "action": "stop"}
        self.assertTrue(all(checks_for(report).values()))
        for entry in report["coverage"][:2]:
            entry.update(status="unavailable", explicit_failures=entry["selected"],
                         positive_records=0)
        self.assertTrue(checks_for(report, restricted=True)["sources_partial"])
        self.assertFalse(checks_for(report)["sources_partial"])
        report["coverage"][0]["positive_records"] = 1
        self.assertFalse(checks_for(report, restricted=True)["sources_partial"])
        report["coverage"][0]["explicit_failures"] = 1
        self.assertFalse(checks_for(report)["sources_partial"])
        report["safe_for_mutation"] = True
        self.assertFalse(checks_for(report)["operation_blocked"])

    def test_unavailable(self):
        def fail(*args):
            raise ValueError("private detail")
        result = collect(reader=fail)
        self.assertFalse(any(result["checks"].values()))
        self.assertNotIn("private detail", repr(result))
