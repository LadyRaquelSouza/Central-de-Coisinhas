"""Opt-in descriptive probe of existing systemd observer."""
import json
from .core import Resource, Scope, Runtime, Startup
from .systemd import SystemdObserver

TARGETS = (Resource("systemd", Scope.USER, "dbus-broker.service"),
           Resource("systemd", Scope.SYSTEM, "systemd-journald.service"))


def collect(*, observer=None):
    observer = SystemdObserver() if observer is None else observer
    checks = {}
    for resource in TARGETS:
        try:
            result = observer.observe(resource)
            if result.resource != resource:
                raise ValueError("Mismatched observation")
            checks[resource.scope.value] = {
                "runtime": result.runtime.value,
                "startup": result.startup.value,
            }
        except (OSError, ValueError):
            checks[resource.scope.value] = {
                "runtime": Runtime.UNAVAILABLE.value,
                "startup": Startup.UNAVAILABLE.value,
            }
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["fixed canonical targets only", "aliases may be rejected",
                            "no inventory or dependency proof",
                            "no authorization or mutation"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
