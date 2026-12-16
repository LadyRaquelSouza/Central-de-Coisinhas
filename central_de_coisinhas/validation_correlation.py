"""Read-only correlation probe for PID 1 and the system init scope."""
import json
from time import monotonic_ns
from .core import Scope
from .inventory import discover_units
from .relations import collect_relations
from .relation_graph import Node, consolidate
from .cgroup_context import collect as collect_membership
from .cgroup_units import collect as collect_units, correlate

TARGET = Node(Scope.SYSTEM, "init.scope")


def collect(*, discover=discover_units, relations=collect_relations,
            membership=collect_membership, units=collect_units,
            clock=monotonic_ns):
    inventory = discover()
    checks = {"listed": any(u.scope is TARGET.scope and u.name == TARGET.name
                            for u in inventory.units),
              "unit_observed": False, "process_observed": False,
              "exact_match": False}
    if checks["listed"]:
        try:
            graph = consolidate(inventory, relations(inventory,
                                ((TARGET.scope, TARGET.name),)))
            if (TARGET in graph.observed and dict(graph.aliases).get(TARGET) == TARGET
                    and not any(i.startswith("conflicting-") for i in graph.issues)):
                unit_batch = units(graph, (TARGET,))
                checks["unit_observed"] = (len(unit_batch.observations) == 1
                    and unit_batch.observations[0].node == TARGET)
                process_batch = membership((1,))
                checks["process_observed"] = (len(process_batch.observations) == 1
                    and not process_batch.unavailable
                    and process_batch.observations[0].identity.pid == 1)
                if checks["unit_observed"] and checks["process_observed"]:
                    result = correlate(process_batch, unit_batch, clock())
                    checks["exact_match"] = (len(result.matches) == 1
                        and result.matches[0].node == TARGET
                        and result.matches[0].identity == process_batch.observations[0].identity
                        and result.matches[0].exact)
        except (OSError, ValueError):
            pass
    return {"schema": 1, "checks": checks,
            "lists_available": inventory.lists_available,
            "safe_for_mutation": False,
            "limitations": ["fixed PID 1 and init.scope only",
                            "namespace and ownership unverified",
                            "separate observations; no consumption proof",
                            "no authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
