import subprocess
import unittest
from unittest.mock import Mock, patch
from central_de_coisinhas.core import Action, Resource, Runtime, Scope, Startup
from central_de_coisinhas.systemd import CommandResult, SystemdObserver, query_arguments, run_query


def output(**changes):
    values = dict(Id="example.service", LoadState="loaded", ActiveState="active",
                  UnitFileState="disabled", CanStart="yes", CanStop="yes",
                  RefuseManualStart="no", RefuseManualStop="no")
    values.update(changes)
    return CommandResult(0, "\n".join(f"{k}={v}" for k, v in values.items()))


class SystemdTests(unittest.TestCase):
    def setUp(self):
        self.resource = Resource("systemd", Scope.USER, "example.service")

    def observe(self, result):
        return SystemdObserver(Mock(return_value=result)).observe(self.resource)

    def test_user_query_is_read_only(self):
        runner = Mock(return_value=output())
        obs = SystemdObserver(runner).observe(self.resource)
        args = runner.call_args.args[0]
        self.assertEqual(args[:4], ("systemctl", "--user", "--no-pager", "show"))
        self.assertEqual(args[-2:], ("--", "example.service"))
        self.assertIs(obs.runtime, Runtime.ACTIVE)
        self.assertIs(obs.startup, Startup.DISABLED)
        self.assertEqual(obs.supported, frozenset(Action))

    def test_system_socket(self):
        resource = Resource("systemd", Scope.SYSTEM, "example.socket")
        runner = Mock(return_value=output(Id="example.socket", ActiveState="inactive"))
        obs = SystemdObserver(runner).observe(resource)
        self.assertIn("--system", runner.call_args.args[0])
        self.assertIs(obs.runtime, Runtime.INACTIVE)

    def test_reject_wrong_adapter_and_template(self):
        for resource in (Resource("other", Scope.USER, "example.service"),
                         Resource("systemd", Scope.USER, "example@.service"),
                         Resource("systemd", Scope.USER, "example.timer")):
            with self.assertRaises(ValueError):
                query_arguments(resource)

    def test_failed_query_and_missing_unit(self):
        for result in (CommandResult(1, ""), output(LoadState="not-found"), output(Id="other.service")):
            obs = self.observe(result)
            self.assertIs(obs.runtime, Runtime.UNAVAILABLE)
            self.assertFalse(obs.supported)

    def test_unknown_startup_is_not_disabled(self):
        for state in ("enabled-runtime", "alias", "generated", "transient", ""):
            obs = self.observe(output(UnitFileState=state))
            self.assertIs(obs.startup, Startup.UNKNOWN)
            self.assertFalse(obs.supported)

    def test_masked_and_transitioning(self):
        for result in (output(UnitFileState="masked-runtime"), output(ActiveState="activating")):
            self.assertFalse(self.observe(result).supported)

    def test_static_and_indirect(self):
        for state in ("static", "indirect"):
            obs = self.observe(output(UnitFileState=state))
            self.assertNotIn(Action.ENABLE, obs.supported)
            self.assertIn(Action.START, obs.supported)

    def test_manual_refusal(self):
        obs = self.observe(output(RefuseManualStart="yes"))
        self.assertNotIn(Action.START, obs.supported)
        self.assertNotIn(Action.RESTART, obs.supported)

    def test_duplicate_property(self):
        result = output()
        self.assertFalse(self.observe(CommandResult(0, result.stdout + "\nId=example.service")).supported)

    def test_timeout_and_missing_binary(self):
        for error in (FileNotFoundError(), subprocess.TimeoutExpired("systemctl", 10)):
            obs = SystemdObserver(Mock(side_effect=error)).observe(self.resource)
            self.assertIs(obs.runtime, Runtime.UNAVAILABLE)

    def test_runner_uses_no_shell(self):
        from central_de_coisinhas.command_origin import command_environment
        with (patch("central_de_coisinhas.command_origin.command_path", return_value="/usr/bin/systemctl"),
              patch("subprocess.run") as runner):
            runner.return_value.returncode = 0
            runner.return_value.stdout = "synthetic"
            argv = query_arguments(self.resource)
            self.assertEqual(run_query(argv), CommandResult(0, "synthetic"))
            runner.assert_called_once_with(("/usr/bin/systemctl", *argv[1:]),
                                           capture_output=True, text=True, timeout=10,
                                           check=False, shell=False, env=command_environment(),
                                           cwd="/", stdin=subprocess.DEVNULL)
