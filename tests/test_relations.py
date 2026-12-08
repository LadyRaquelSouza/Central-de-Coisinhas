import unittest
from central_de_coisinhas.core import Scope
from central_de_coisinhas.inventory import Inventory, Unit
from central_de_coisinhas.relations import (
    RELATIONS, parse_relations, relation_arguments, collect_relations, MAX_UNITS,
)
from central_de_coisinhas.systemd import CommandResult


def fixture(**updates):
    data = {"Id": "example.service", "Names": "example.service alias.service",
            "LoadState": "loaded", **dict.fromkeys(RELATIONS, "")}
    data.update(updates)
    return "\n".join(f"{k}={v}" for k, v in data.items())


class RelationTests(unittest.TestCase):
    def test_alias_and_distinct_relations(self):
        result = parse_relations(Scope.USER, "alias.service",
            fixture(Requires="helper.service", After="helper.service", TriggeredBy="example.socket"))
        self.assertEqual(result.canonical, "example.service")
        self.assertEqual({e.kind for e in result.edges}, {"Requires", "After", "TriggeredBy"})
        self.assertEqual(result.missing, ())

    def test_missing_is_not_empty(self):
        result = parse_relations(Scope.USER, "example.service", fixture().replace("Requires=\n", ""))
        self.assertIn("Requires", result.missing)

    def test_wrong_identity_rejected(self):
        with self.assertRaises(ValueError):
            parse_relations(Scope.USER, "other.service", fixture())

    def test_invalid_output(self):
        for raw in (fixture() + "\nId=other.service", fixture(Requires="invalid"),
                    fixture(LoadState="not-found"), fixture(Names="alias.service"),
                    fixture(After="helper.service helper.service")):
            with self.assertRaises(ValueError):
                parse_relations(Scope.USER, "example.service", raw)

    def test_arguments(self):
        argv = relation_arguments(Scope.SYSTEM, "example.service")
        self.assertIn("--system", argv)
        self.assertEqual(argv[-2:], ("--", "example.service"))
        self.assertIn("show", argv)
        for name in ("example@.service", "-bad.service", "example*.service"):
            with self.assertRaises(ValueError):
                relation_arguments(Scope.USER, name)

    def test_partial_report(self):
        inv = Inventory((Unit(Scope.USER, "example.service"), Unit(Scope.SYSTEM, "example.service")), ())
        report = collect_relations(inv, [(Scope.USER, "example.service")],
            lambda argv: CommandResult(0, fixture(Requires="outside.service")))
        self.assertEqual(len(report.observations), 1)
        self.assertIn("inventory-not-fully-inspected", report.issues)
        self.assertIn("user:example.service:targets-outside-inventory", report.issues)
        self.assertFalse(report.safe_for_mutation)

    def test_failure_preserves_other_scope(self):
        inv = Inventory(tuple(Unit(s, "example.service") for s in Scope), ("prior-gap",))
        report = collect_relations(inv, [(s, "example.service") for s in Scope],
            lambda argv: CommandResult(1, "") if "--user" in argv else CommandResult(0, fixture()))
        self.assertEqual(len(report.observations), 1)
        self.assertEqual(report.observations[0].scope, Scope.SYSTEM)
        self.assertIn("prior-gap", report.issues)

    def test_selection_limits(self):
        inv = Inventory((Unit(Scope.USER, "example.service"),), ())
        for selection in ([], [(Scope.SYSTEM, "example.service")],
                          [(Scope.USER, "example.service")] * (MAX_UNITS + 1)):
            with self.assertRaises(ValueError):
                collect_relations(inv, selection)

    def test_no_safety_even_with_all_properties(self):
        inv = Inventory((Unit(Scope.USER, "example.service"),), ())
        report = collect_relations(inv, [(Scope.USER, "example.service")],
            lambda argv: CommandResult(0, fixture()))
        self.assertEqual(report.issues, ())
        self.assertFalse(report.safe_for_mutation)
