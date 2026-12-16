"""Opt-in fixed session D-Bus name/process observation, without activation."""
import json
from time import monotonic_ns
from .dbus_processes import collect as collect_processes
from .dbus_context import Scope, valid_bus_id, valid_name
from .validation_dbus import TARGET
from .state_evidence import MAX_AGE_NS


def collect(*, collector=collect_processes, clock=monotonic_ns):
    checks = {"bus_observed": False, "owner_process_observed": False}
    try:
        result = collector(Scope.SESSION, (TARGET,))
        now = clock()
        checks["bus_observed"] = (result.scope is Scope.SESSION
            and result.bus_id is not None and valid_bus_id(result.bus_id))
        checks["owner_process_observed"] = (
            checks["bus_observed"] and not result.unavailable
            and len(result.candidates) == 1
            and all(c.name == TARGET and valid_name(c.unique_name, True)
                    and 0 <= c.started_ns <= c.finished_ns <= now
                    and now-c.started_ns <= MAX_AGE_NS for c in result.candidates))
    except (OSError, ValueError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["fixed session bus name; no activation",
                            "separate connections and process observations",
                            "no authenticated ownership or unit attribution",
                            "no consumption proof or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
