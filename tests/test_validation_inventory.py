import unittest
from central_de_coisinhas.core import Scope
from central_de_coisinhas.inventory import discover_units
from central_de_coisinhas.systemd import CommandResult
from central_de_coisinhas.validation_inventory import collect


class InventoryValidationTests(unittest.TestCase):
    def test_installed_only_and_loaded_counts_without_names(self):
        def run(argv):
            if "--system" in argv:
                return CommandResult(0, "")
            if "list-unit-files" in argv:
                return CommandResult(0, "private.service disabled\n"
                                     r"example\x2dname.service" " enabled\n")
            return CommandResult(0, r"example\x2dname.service" " loaded active running\n")
        result = collect(discover=lambda: discover_units(run))
        user = result["checks"]["user"]
        self.assertEqual(user["services"], 2)
        self.assertEqual(user["services_installed_not_listed_loaded"], 1)
        self.assertEqual(user["services_active"], 1)
        self.assertEqual(user["services_disabled"], 1)
        self.assertEqual(user["escaped_units"], 1)
        self.assertTrue(result["lists_available"])
        self.assertFalse(result["safe_for_mutation"])
        self.assertNotIn("private.service", repr(result))

    def test_partial_failure_is_explicit(self):
        def run(argv):
            if "--user" in argv and "list-units" in argv:
                return CommandResult(1, "private error")
            return CommandResult(0, "example.service disabled\n"
                                 if "list-unit-files" in argv else "")
        result = collect(discover=lambda: discover_units(run))
        user = result["checks"]["user"]
        self.assertTrue(user["installed_list_available"])
        self.assertFalse(user["loaded_list_available"])
        self.assertFalse(result["lists_available"])
        self.assertNotIn("private error", repr(result))
