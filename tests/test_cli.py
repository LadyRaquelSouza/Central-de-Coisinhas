import contextlib
import io
import json
import unittest
from unittest.mock import patch
from central_de_coisinhas.cli import main
from central_de_coisinhas.core import Resource, Scope, Runtime, Startup, Observation, Action
from central_de_coisinhas.diagnostics import MemoryResult, LogResult
from central_de_coisinhas.metrics import Memory
from central_de_coisinhas.registry import Registry
from central_de_coisinhas.xdg import Inventory


class CliTests(unittest.TestCase):
    def invoke(self, args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = main(args)
        return code, json.loads(out.getvalue()) if out.getvalue() else None

    def test_status(self):
        r = Resource("systemd", Scope.SYSTEM, "example.service")
        with patch("central_de_coisinhas.cli.SystemdObserver") as observer:
            observer.return_value.observe.return_value = Observation(r, Runtime.ACTIVE, Startup.DISABLED, frozenset({Action.STOP}))
            code, data = self.invoke(["status", "example.service", "--scope", "system"])
            self.assertEqual(code, 0)
            self.assertEqual(data["runtime"], "active")
            observer.return_value.observe.assert_called_once_with(r)

    def test_unavailable(self):
        r = Resource("systemd", Scope.USER, "example.service")
        with patch("central_de_coisinhas.cli.SystemdObserver") as observer:
            observer.return_value.observe.return_value = Observation(r, Runtime.UNAVAILABLE, Startup.UNAVAILABLE, frozenset())
            self.assertEqual(self.invoke(["status", r.identifier])[0], 1)

    def test_memory_zero(self):
        with patch("central_de_coisinhas.cli.unit_memory", return_value=MemoryResult(0, "synthetic")):
            self.assertEqual(self.invoke(["memory", "example.service"])[0], 0)

    def test_logs(self):
        with patch("central_de_coisinhas.cli.unit_logs", return_value=LogResult(("synthetic",), True, "visible")) as runner:
            code, data = self.invoke(["logs", "example.service", "--lines", "2"])
            self.assertEqual(code, 0)
            self.assertEqual(data["lines"], ["synthetic"])
            self.assertEqual(runner.call_args.args[1], 2)

    def test_metrics_no_boot_identity(self):
        with patch("central_de_coisinhas.cli.sample") as sampler:
            sampler.return_value.memory = Memory(100, 50, 20, 10)
            code, data = self.invoke(["metrics"])
            self.assertEqual(code, 0)
            self.assertEqual(data["swap_used"], 10)
            self.assertNotIn("boot_id", data)

    def test_autostart_incomplete(self):
        with patch("central_de_coisinhas.cli.discover", return_value=Inventory((), False)):
            self.assertEqual(self.invoke(["autostart"]), (1, {"complete": False, "entries": []}))

    def test_registry(self):
        with patch("central_de_coisinhas.cli.read_registry", return_value=Registry()):
            self.assertEqual(self.invoke(["registry"]), (0, []))

    def test_query_failure(self):
        with patch("central_de_coisinhas.cli.sample", side_effect=OSError):
            self.assertEqual(self.invoke(["metrics"]), (1, None))

    def test_mutations_and_invalid_line_limits_rejected(self):
        for args in (["start", "example.service"], ["logs", "example.service", "--lines", "201"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
                main(args)
            self.assertEqual(exc.exception.code, 2)
