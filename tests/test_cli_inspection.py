import unittest
from uuid import UUID
from central_de_coisinhas.boot_clock import BootSample
from central_de_coisinhas.local_inspection import BUDGET_NS
from unittest.mock import patch
from central_de_coisinhas.cli import build_parser, main
from central_de_coisinhas.cli_inspection import query, summary, handle_inspection
from central_de_coisinhas.core import Scope, Action, Resource, Policy
from central_de_coisinhas.registry import Registry, Registration
from central_de_coisinhas.relation_graph import Node
from central_de_coisinhas.inventory import Inventory, Unit
from central_de_coisinhas.relations import RelationReport, UnitRelations
from central_de_coisinhas.source_coverage import Selection
from central_de_coisinhas.local_inspection import inspect

A = Node(Scope.USER, "example.service")
B = Node(Scope.SYSTEM, "other.service")
INV = Inventory((Unit(A.scope, A.name), Unit(B.scope, B.name)), ())
OBS = UnitRelations(A.scope, A.name, A.name, (A.name,), "loaded", (), ())


class CliInspectionTests(unittest.TestCase):
    def test_query_explicit_selection(self):
        calls = []
        def relations(inventory, selected):
            calls.append(selected)
            return RelationReport((OBS,), ())
        result = query(A, Action.STOP, Selection(), discover=lambda: INV,
                       relations=relations,
                       inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1))
        self.assertEqual(calls, [((A.scope, A.name),)])
        output = summary(result)
        self.assertFalse(output["safe_for_mutation"])
        self.assertTrue(output["identity_consistent"])
        self.assertEqual(output["action"], "stop")
        self.assertEqual(output["target"]["name"], A.name)
        self.assertEqual(len(output["coverage"]), 7)

    def test_template_rejected_before_discovery(self):
        with self.assertRaises(ValueError):
            query(Node(Scope.USER, "a@.service"), Action.STOP, Selection(),
                  discover=lambda: self.fail("Unexpected discovery"))

    def test_limit_before_discovery(self):
        units = tuple(Node(Scope.USER, f"u{i}.service") for i in range(32))
        with self.assertRaises(ValueError):
            query(A, Action.STOP, Selection(units=units),
                  discover=lambda: self.fail("Unexpected discovery"))

    def test_parser_selection(self):
        args = build_parser().parse_args(["inspect", A.name, "--action", "stop",
                    "--pid", "42", "--unit", "system:other.service",
                    "--bus-scope", "session", "--bus-name", "org.example.A"])
        def reader(target, action, selection):
            self.assertEqual(target, A)
            self.assertEqual(action, Action.STOP)
            self.assertEqual(selection.pids, (42,))
            self.assertEqual(selection.units, (B,))
            self.assertEqual(selection.bus_scope.value, "session")
            self.assertEqual(selection.bus_names, ("org.example.A",))
            return query(A, action, Selection(), discover=lambda: INV,
                         relations=lambda *a: RelationReport((OBS,), ()),
                         inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1))
        values = []
        self.assertEqual(handle_inspection(args, values.append, reader=reader, registry_reader=Registry), 0)
        self.assertFalse(values[0]["safe_for_mutation"])

    def test_invalid_pid(self):
        args = build_parser().parse_args(["inspect", A.name, "--action", "stop", "--pid", "0"])
        with self.assertRaises(ValueError):
            handle_inspection(args, lambda x: None,
                              reader=lambda *a: self.fail("Unexpected query"))

    def test_missing_unit_scope(self):
        args = build_parser().parse_args(["inspect", A.name, "--action", "stop", "--unit", B.name])
        with self.assertRaises(ValueError):
            handle_inspection(args, lambda x: None,
                              reader=lambda *a: self.fail("Unexpected query"))

    def test_main_dispatch(self):
        with patch("central_de_coisinhas.cli.handle_inspection", return_value=0) as handler:
            with patch("central_de_coisinhas.cli.handle", side_effect=AssertionError):
                self.assertEqual(main(["inspect", A.name, "--action", "stop"]), 0)
        handler.assert_called_once()

    def test_no_raw_process_or_socket_fields(self):
        result = query(A, Action.STOP, Selection(), discover=lambda: INV,
                       relations=lambda *a: RelationReport((OBS,), ()),
                       inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1))
        output = summary(result)
        for field in ("selection", "context", "binding", "started_ns", "finished_ns"):
            self.assertNotIn(field, output)

    def test_fundamental_alias_restriction_shared(self):
        alias = Node(Scope.SYSTEM, "alias.service")
        canonical = Node(Scope.SYSTEM, "dbus.service")
        inv = Inventory((Unit(alias.scope, alias.name), Unit(canonical.scope, canonical.name)), ())
        obs = UnitRelations(alias.scope, alias.name, canonical.name,
                            (alias.name, canonical.name), "loaded", (), ())
        result = query(alias, Action.STOP, Selection(), discover=lambda: inv,
                       relations=lambda *a: RelationReport((obs,), ()),
                       inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1))
        output = summary(result)
        self.assertIn("fundamental:system-bus", output["issues"])
        self.assertEqual(output["operation_status"], "blocked")
        self.assertFalse(output["safe_for_mutation"])

    def test_saved_policy_status(self):
        result = query(A, Action.STOP, Selection(), discover=lambda: INV,
                       relations=lambda *a: RelationReport((OBS,), ()),
                       inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1))
        resource = Resource("systemd", A.scope, A.name)
        for registry, status in (
            (Registry(), "not-registered"),
            (Registry((Registration(resource),)), "protected"),
            (Registry((Registration(resource, Policy(frozenset((Action.START,)), False)),)), "action-not-allowed"),
            (Registry((Registration(resource, Policy(frozenset((Action.STOP,)), False)),)), "local-intent-only"),
        ):
            output = summary(result, registry)
            self.assertEqual(output["local_policy"]["status"], status)
            self.assertFalse(output["safe_for_mutation"])
            self.assertEqual(output["operation_status"], "blocked")

    def test_alias_protection(self):
        alias = Node(A.scope, "alias.service")
        identity = UnitRelations(A.scope, A.name, A.name, (A.name, alias.name), "loaded", (), ())
        result = query(A, Action.STOP, Selection(), discover=lambda: INV,
                       relations=lambda *a: RelationReport((identity,), ()),
                       inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1))
        registry = Registry((Registration(Resource("systemd", A.scope, A.name),
                             Policy(frozenset((Action.STOP,)), False)),
                             Registration(Resource("systemd", alias.scope, alias.name))))
        self.assertEqual(summary(result, registry)["local_policy"]["status"], "alias-protected")

    def test_query_expiry_after_inventory_prevents_relations(self):
        start = BootSample(UUID(int=1), 1)
        samples = iter((start, start, BootSample(start.boot_id, 1+BUDGET_NS)))
        with self.assertRaisesRegex(ValueError, "boot-clock-expired"):
            query(A, Action.START, Selection(), discover=lambda: INV,
                  relations=lambda *a: self.fail("Unexpected relations"),
                  boot_reader=lambda: next(samples))

    def test_query_boot_change_prevents_dynamic_inspection(self):
        start = BootSample(UUID(int=1), 1)
        samples = iter((start, start, start, BootSample(UUID(int=2), 2)))
        with self.assertRaisesRegex(ValueError, "boot-identity-changed"):
            query(A, Action.START, Selection(), discover=lambda: INV,
                  relations=lambda *a: RelationReport((OBS,), ()),
                  inspector=lambda *a, **k: self.fail("Unexpected inspection"),
                  boot_reader=lambda: next(samples))

    def test_query_expiry_after_dynamic_inspection(self):
        start = BootSample(UUID(int=1), 1)
        samples = iter((start, start, start, start, start,
                        BootSample(start.boot_id, 1+BUDGET_NS)))
        with self.assertRaisesRegex(ValueError, "boot-clock-expired"):
            query(A, Action.START, Selection(), discover=lambda: INV,
                  relations=lambda *a: RelationReport((OBS,), ()),
                  inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1,
                                                    boot_reader=lambda: start),
                  boot_reader=lambda: next(samples))

    def test_query_missing_boot_prevents_discovery(self):
        with self.assertRaisesRegex(ValueError, "boot-clock-unavailable"):
            query(A, Action.START, Selection(), discover=lambda: self.fail("Unexpected discovery"),
                  boot_reader=lambda: None)

    def test_start_query_records_outer_window_without_disclosure(self):
        start = BootSample(UUID(int=1), 1)
        result = query(A, Action.START, Selection(), discover=lambda: INV,
                       relations=lambda *a: RelationReport((OBS,), ()),
                       inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1,
                                                        boot_reader=lambda: start),
                       boot_reader=lambda: start)
        self.assertEqual(result.query_boot_start, start)
        self.assertEqual(result.query_boot_finish, start)
        output = summary(result)
        self.assertEqual(output["action"], "start")
        self.assertFalse(output["safe_for_mutation"])
        self.assertNotIn(str(start.boot_id), repr(output))
        self.assertNotIn("query_boot_start", output)

    def test_intermediate_boot_regression_prevents_relations(self):
        start = BootSample(UUID(int=1), 1)
        samples = iter((start, BootSample(start.boot_id, 10),
                        BootSample(start.boot_id, 5)))
        with self.assertRaisesRegex(ValueError, "boot-clock-regressed"):
            query(A, Action.START, Selection(), discover=lambda: INV,
                  relations=lambda *a: self.fail("Unexpected relations"),
                  boot_reader=lambda: next(samples))

    def test_intermediate_boot_regression_after_inspection(self):
        start = BootSample(UUID(int=1), 1)
        samples = iter((start, start, start, start,
                        BootSample(start.boot_id, 10), BootSample(start.boot_id, 5)))
        with self.assertRaisesRegex(ValueError, "boot-clock-regressed"):
            query(A, Action.STOP, Selection(), discover=lambda: INV,
                  relations=lambda *a: RelationReport((OBS,), ()),
                  inspector=lambda *a, **k: inspect(*a, **k, clock=lambda: 1,
                                                    boot_reader=lambda: start),
                  boot_reader=lambda: next(samples))
