import unittest
from central_de_coisinhas.core import Scope
from central_de_coisinhas.systemd import CommandResult
from central_de_coisinhas.inventory import discover_units, parse_list, arguments


class InventoryTests(unittest.TestCase):
    def test_union_and_scope(self):
        def run(argv):
            installed = "list-unit-files" in argv
            if installed:
                return CommandResult(0, "example.service enabled enabled\nexample.timer disabled disabled\n")
            return CommandResult(0, "example.service loaded active running Example\nexample.scope loaded active running Example\n")
        result = discover_units(run)
        self.assertTrue(result.lists_available)
        self.assertFalse(result.safe_for_mutation)
        self.assertEqual(len(result.units), 6)
        service = next(x for x in result.units if x.scope is Scope.USER and x.name == "example.service")
        self.assertEqual((service.file_state, service.active_state), ("enabled", "active"))
        timer = next(x for x in result.units if x.name == "example.timer")
        self.assertIsNone(timer.active_state)

    def test_failed_scope_preserves_other_results(self):
        def run(argv):
            return CommandResult(1, "") if "--user" in argv else CommandResult(0, "")
        result = discover_units(run)
        self.assertFalse(result.lists_available)
        self.assertEqual(len(result.issues), 2)
        self.assertFalse(result.safe_for_mutation)

    def test_malformed_rows_rejected(self):
        for raw in ("unexpected footer", "example.service enabled\nexample.service disabled", "-example.service enabled", "example.future enabled"):
            with self.assertRaises(ValueError):
                parse_list(raw, True)

    def test_context_types_and_template(self):
        raw = "example@.service static\nexample.target static\nexample.mount generated\nexample.slice static\nexample.socket enabled\nexample.path static\n"
        self.assertEqual(len(parse_list(raw, True)), 6)

    def test_escaped_identity(self):
        self.assertIn(r"example\x2dname.device", parse_list(r"example\x2dname.device static", True))
        with self.assertRaises(ValueError):
            parse_list(r"example\\x2dname.device static", True)

    def test_escape_tokens_preserve_literal_identity(self):
        from central_de_coisinhas.inventory import valid_unit
        from central_de_coisinhas.relations import relation_arguments
        escaped = r"example\x2dname@autostart.service"
        plain = "example-name@autostart.service"
        rows = parse_list(f"{escaped} static\n{plain} static\n", True)
        self.assertEqual(set(rows), {escaped, plain})
        self.assertEqual(relation_arguments(Scope.USER, escaped)[-2:], ("--", escaped))
        for name in (r"example\q.service", r"example\x2.service",
                     r"example\xzz.service", r"example\.service",
                     "a" * 248 + r"\x2d.service"):
            with self.subTest(name=name):
                self.assertFalse(valid_unit(name))
                with self.assertRaises(ValueError):
                    relation_arguments(Scope.USER, name)

    def test_arguments_read_only(self):
        for scope in Scope:
            for installed in (True, False):
                argv = arguments(scope, installed)
                self.assertIn("--all", argv)
                self.assertIn("--no-legend", argv)
                self.assertIn(argv[-2], ("list-units", "list-unit-files"))

    def test_partial_parse_not_trusted(self):
        result = discover_units(lambda argv: CommandResult(0, "example.service enabled\ninvalid"))
        self.assertEqual(result.units, ())
        self.assertEqual(len(result.issues), 4)

    def test_root_context_units(self):
        for installed, raw in (
            (True, "-.mount generated\n-.slice static\nexample.service enabled"),
            (False, "-.mount loaded active mounted Root\n-.slice loaded active active Root\nexample.service loaded active running Example"),
        ):
            rows = parse_list(raw, installed)
            self.assertEqual(set(rows), {"-.mount", "-.slice", "example.service"})

    def test_root_context_not_mutation_target(self):
        from central_de_coisinhas.inventory import valid_unit
        from central_de_coisinhas.relations import relation_arguments
        from central_de_coisinhas.core import Resource
        from central_de_coisinhas.registry import Registration
        for name in ("-.mount", "-.slice"):
            self.assertTrue(valid_unit(name))
            self.assertEqual(relation_arguments(Scope.SYSTEM, name)[-2:], ("--", name))
            with self.assertRaises(ValueError):
                Registration(Resource("systemd", Scope.SYSTEM, name))
        self.assertFalse(valid_unit("-example.service"))
        self.assertFalse(valid_unit("--help"))
        self.assertFalse(valid_unit(None))
