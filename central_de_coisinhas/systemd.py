"""Read-only systemd adapter with an injectable command runner."""
from dataclasses import dataclass
import subprocess
from .command_origin import prepare
from typing import Callable
from .core import Action, Observation, Resource, Runtime, Scope, Startup

PROPERTIES = ("Id", "LoadState", "ActiveState", "UnitFileState", "CanStart", "CanStop",
              "CanReload", "RefuseManualStart", "RefuseManualStop")


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str


def run_query(argv: tuple[str, ...]) -> CommandResult:
    argv, env = prepare(argv)
    result = subprocess.run(argv, capture_output=True, text=True, timeout=10,
                            check=False, shell=False, env=env, cwd="/", stdin=subprocess.DEVNULL)
    return CommandResult(result.returncode, result.stdout)


def query_arguments(resource: Resource) -> tuple[str, ...]:
    if resource.adapter != "systemd" or not resource.identifier.endswith((".service", ".socket")):
        raise ValueError("Unsupported systemd resource")
    if resource.identifier.endswith(("@.service", "@.socket")):
        raise ValueError("Template requires an instance")
    scope = "--user" if resource.scope is Scope.USER else "--system"
    return ("systemctl", scope, "--no-pager", "show",
            *("--property=" + prop for prop in PROPERTIES), "--", resource.identifier)


def unavailable(resource: Resource) -> Observation:
    return Observation(resource, Runtime.UNAVAILABLE, Startup.UNAVAILABLE, frozenset())


def parse_observation(resource: Resource, result: CommandResult) -> Observation:
    if result.returncode != 0:
        return unavailable(resource)
    values = {}
    for line in result.stdout.splitlines():
        key, separator, value = line.partition("=")
        if separator and key in PROPERTIES:
            if key in values:
                return unavailable(resource)
            values[key] = value
    if values.get("Id") != resource.identifier:
        return unavailable(resource)
    if values.get("LoadState") != "loaded":
        return unavailable(resource)
    runtime = {
        "active": Runtime.ACTIVE, "inactive": Runtime.INACTIVE,
        "failed": Runtime.FAILED, "activating": Runtime.TRANSITIONING,
        "deactivating": Runtime.TRANSITIONING, "reloading": Runtime.TRANSITIONING,
        "refreshing": Runtime.TRANSITIONING,
    }.get(values.get("ActiveState"), Runtime.UNKNOWN)
    startup = {
        "enabled": Startup.ENABLED, "disabled": Startup.DISABLED,
        "static": Startup.STATIC, "masked": Startup.MASKED,
        "masked-runtime": Startup.MASKED, "indirect": Startup.INDIRECT,
    }.get(values.get("UnitFileState"), Startup.UNKNOWN)
    # Runtime-only enablement, aliases, generated and transient units are
    # deliberately not mapped to persistent startup policies.
    supported = set()
    if values.get("CanStart") == "yes" and values.get("RefuseManualStart") == "no":
        supported.add(Action.START)
    if values.get("CanStop") == "yes" and values.get("RefuseManualStop") == "no":
        supported.add(Action.STOP)
    if {Action.START, Action.STOP} <= supported:
        supported.add(Action.RESTART)
    if startup in (Startup.ENABLED, Startup.DISABLED):
        supported.update((Action.ENABLE, Action.DISABLE))
    if runtime in (Runtime.UNKNOWN, Runtime.UNAVAILABLE, Runtime.TRANSITIONING) or startup in (
        Startup.UNKNOWN, Startup.UNAVAILABLE, Startup.MASKED
    ):
        supported.clear()
    return Observation(resource, runtime, startup, frozenset(supported))


class SystemdObserver:
    def __init__(self, runner: Callable[[tuple[str, ...]], CommandResult] = run_query):
        self._runner = runner

    def observe(self, resource: Resource) -> Observation:
        argv = query_arguments(resource)
        try:
            result = self._runner(argv)
        except (OSError, subprocess.SubprocessError, UnicodeError, ValueError):
            return unavailable(resource)
        return parse_observation(resource, result)
