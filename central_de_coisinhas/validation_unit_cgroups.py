"""Read-only unit cgroup probe with fixed targets and minimized output."""
import json
from .inventory import discover_units
from .relations import collect_relations
from .relation_graph import Node, consolidate
from .cgroup_units import collect as collect_cgroups
from .validation_relations import TARGETS


def collect(*, discover=discover_units, relations=collect_relations,
            cgroups=collect_cgroups):
    inventory = discover()
    known = {(u.scope, u.name) for u in inventory.units}
    checks = {}
    for scope, name in TARGETS:
        node = Node(scope, name)
        result = {"listed": (scope, name) in known,
                  "identity_observed": False, "cgroup_observed": False}
        if result["listed"]:
            try:
                graph = consolidate(inventory, relations(inventory, ((scope, name),)))
                if (node in graph.observed and dict(graph.aliases).get(node) == node
                        and not any(issue.startswith("conflicting-") for issue in graph.issues)):
                    result["identity_observed"] = True
                    batch = cgroups(graph, (node,))
                    result["cgroup_observed"] = (
                        len(batch.observations) == 1
                        and batch.observations[0].node == node)
            except (OSError, ValueError):
                pass
        checks[scope.value] = result
    return {"schema": 1, "checks": checks,
            "lists_available": inventory.lists_available,
            "safe_for_mutation": False,
            "limitations": ["fixed canonical targets only",
                            "separate snapshots; no authenticated identity",
                            "no process correlation or resource consumption",
                            "no authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
