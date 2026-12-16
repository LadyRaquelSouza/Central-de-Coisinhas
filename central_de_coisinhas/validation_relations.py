"""Fixed read-only relationship probe with aggregate output."""
import json
from .core import Scope
from .inventory import discover_units
from .relations import collect_relations

TARGETS = ((Scope.USER, "dbus-broker.service"),
           (Scope.SYSTEM, "systemd-journald.service"))


def collect(*, discover=discover_units, relations=collect_relations):
    inventory = discover()
    known = {(u.scope, u.name) for u in inventory.units}
    checks = {}
    for scope, name in TARGETS:
        result = {"listed": (scope, name) in known, "observed": False}
        if result["listed"]:
            try:
                report = relations(inventory, ((scope, name),))
                observations = report.observations
                if len(observations) == 1:
                    observation = observations[0]
                    if (observation.scope is scope and observation.requested == name
                            and observation.canonical == name
                            and name in observation.aliases
                            and observation.load_state == "loaded"):
                        result.update(observed=True,
                                      aliases=len(observation.aliases),
                                      edges=len(observation.edges),
                                      missing_properties=len(observation.missing),
                                      targets_outside_inventory=sum(
                                          (edge.scope, edge.target) not in known
                                          for edge in observation.edges))
            except (OSError, ValueError):
                pass
        checks[scope.value] = result
    return {"schema": 1, "checks": checks,
            "lists_available": inventory.lists_available,
            "safe_for_mutation": False,
            "limitations": ["fixed canonical targets only",
                            "separate snapshots; no authenticated identity",
                            "edge counts are not consumer safety",
                            "no complete graph or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
