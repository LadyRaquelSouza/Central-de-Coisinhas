"""Read-only system bus correlation for fixed PID 1 and init.scope."""
import json
from time import monotonic_ns
from .dbus_context import Scope
from .dbus_processes import collect as collect_bus
from .dbus_units import review
from .inventory import discover_units
from .relations import collect_relations
from .relation_graph import consolidate
from .cgroup_context import collect as collect_membership
from .cgroup_units import collect as collect_units
from .validation_correlation import TARGET
from .validation_dbus import TARGET as BUS_NAME


def matches(bus, processes, units, now):
    result = review(bus, processes, units, now)
    return (bus.scope is Scope.SYSTEM and bus.bus_id is not None
            and not bus.unavailable and len(bus.candidates) == 1
            and bus.candidates[0].name == BUS_NAME
            and bus.candidates[0].identity.pid == 1
            and len(result.matches) == 1
            and result.matches[0].identity == bus.candidates[0].identity
            and result.matches[0].node == TARGET and result.matches[0].exact
            and not result.safe_for_mutation)


def collect():
    checks = {"listed": False, "unit_observed": False,
              "bus_process_observed": False, "membership_observed": False,
              "exact_match": False}
    try:
        inventory = discover_units()
        checks["listed"] = any(u.scope is TARGET.scope and u.name == TARGET.name
                               for u in inventory.units)
        if checks["listed"]:
            graph = consolidate(inventory, collect_relations(
                inventory, ((TARGET.scope, TARGET.name),)))
            if (TARGET in graph.observed and dict(graph.aliases).get(TARGET) == TARGET
                    and not any(i.startswith("conflicting-") for i in graph.issues)):
                units = collect_units(graph, (TARGET,))
                checks["unit_observed"] = (len(units.observations) == 1
                                           and units.observations[0].node == TARGET)
                bus = collect_bus(Scope.SYSTEM, (BUS_NAME,))
                checks["bus_process_observed"] = (bus.scope is Scope.SYSTEM
                    and bus.bus_id is not None and not bus.unavailable
                    and len(bus.candidates) == 1 and bus.candidates[0].name == BUS_NAME
                    and bus.candidates[0].identity.pid == 1)
                processes = collect_membership((1,))
                checks["membership_observed"] = (not processes.unavailable
                    and len(processes.observations) == 1
                    and processes.observations[0].identity.pid == 1)
                checks["exact_match"] = (checks["unit_observed"]
                    and checks["bus_process_observed"] and checks["membership_observed"]
                    and matches(bus, processes, units, monotonic_ns()))
    except (OSError, ValueError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["fixed system bus name, PID 1 and init.scope",
                            "separate observations; namespace unverified",
                            "no authenticated ownership or consumption proof",
                            "no authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
