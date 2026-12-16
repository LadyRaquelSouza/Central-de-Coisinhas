"""Minimized real inspection of a fixed protected system service."""
import json
from .core import Scope, Action
from .relation_graph import Node
from .dbus_context import Scope as BusScope
from .source_coverage import Selection
from .cli_inspection import query, summary

TARGET = Node(Scope.SYSTEM, "systemd-journald.service")
SELECTION = Selection(pids=(1,), units=(Node(Scope.SYSTEM, "init.scope"),),
                      bus_scope=BusScope.SYSTEM,
                      bus_names=("org.freedesktop.systemd1",))


def checks_for(report):
    coverage = {e["source"]: e for e in report["coverage"]}
    return {"identity_consistent": report["identity_consistent"] is True,
            "target_preserved": report["target"] == {
                "scope": TARGET.scope.value, "name": TARGET.name},
            "selection_preserved": all(
                coverage.get(source, {}).get("selected") == count
                for source, count in (("tcp", 2), ("unix", 1), ("membership", 1),
                                      ("units", 1), ("dbus", 1))),
            "sources_partial": all(
                coverage.get(source, {}).get("status") == "partial"
                and coverage[source]["explicit_failures"] == 0
                for source in ("tcp", "unix", "membership", "units", "dbus")),
            "operation_blocked": (report["safe_for_mutation"] is False
                                  and report["operation_status"] == "blocked"
                                  and report["action"] == Action.STOP.value)}


def collect(*, reader=query):
    checks = dict.fromkeys(("identity_consistent", "target_preserved",
                           "selection_preserved", "sources_partial",
                           "operation_blocked"), False)
    try:
        checks = checks_for(summary(reader(TARGET, Action.STOP, SELECTION)))
    except (OSError, ValueError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["fixed system target and explicit selection",
                            "read-only hypothetical STOP inspection",
                            "partial observations; no authenticated ownership",
                            "no consumption proof or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
