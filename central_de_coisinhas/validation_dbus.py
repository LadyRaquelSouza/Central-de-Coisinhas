"""Opt-in bounded D-Bus collector check with a deliberately minimized report.

This checks only the user's local session bus. It never prints bus IDs,
service names, raw replies, exceptions, or process identifiers.
"""
import json

from .dbus_collector import collect as collect_bus
from .dbus_context import Scope

# A fixed, non-privileged observation target. Never start this service.
TARGET = "org.freedesktop.systemd1"


def collect(*, collector=collect_bus):
    try:
        result = collector(Scope.SESSION, (TARGET,))
        if result.context is None:
            status = "unavailable"
        elif result.context.recent:
            status = "reviewed-descriptive-only"
        else:
            status = "stale"
    except (OSError, ValueError, TypeError):
        status = "unavailable"
    return {
        "schema": 1,
        "check": "session-dbus-driver",
        "status": status,
        "auto_start": False,
        "raw_identifiers_included": False,
        "safe_for_mutation": False,
        "limitations": [
            "local D-Bus driver queries only",
            "separate connections; no endpoint authentication",
            "no ownership, dependency or resource-consumption proof",
            "does not validate systemd collector or authorize changes",
        ],
    }


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
