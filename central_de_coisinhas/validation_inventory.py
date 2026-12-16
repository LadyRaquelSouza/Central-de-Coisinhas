"""Opt-in aggregate inventory probe; no names or configuration changes."""
import json
from .core import Scope
from .inventory import discover_units


def collect(*, discover=discover_units):
    inventory = discover()
    checks = {}
    for scope in Scope:
        units = tuple(u for u in inventory.units if u.scope is scope)
        services = tuple(u for u in units if u.name.endswith(".service"))
        checks[scope.value] = {
            "installed_list_available": f"{scope.value}:installed:unavailable" not in inventory.issues,
            "loaded_list_available": f"{scope.value}:loaded:unavailable" not in inventory.issues,
            "units": len(units),
            "services": len(services),
            "services_installed_not_listed_loaded": sum(
                u.file_state is not None and u.load_state is None for u in services),
            "services_active": sum(u.active_state == "active" for u in services),
            "services_inactive": sum(u.active_state == "inactive" for u in services),
            "services_enabled": sum(u.file_state == "enabled" for u in services),
            "services_disabled": sum(u.file_state == "disabled" for u in services),
            "escaped_units": sum("\\" in u.name for u in units),
        }
    return {"schema": 1, "checks": checks,
            "lists_available": inventory.lists_available,
            "safe_for_mutation": False,
            "limitations": ["counts of observed rows only",
                            "lists are separate snapshots",
                            "not-listed-loaded does not prove stopped",
                            "no project discovery or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
