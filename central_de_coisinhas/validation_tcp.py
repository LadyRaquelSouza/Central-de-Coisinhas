"""Opt-in local TCP table probe; no connections or endpoint disclosure."""
import json
import os
from .tcp_endpoints import collect as collect_tables
from .tcp_correlation import inspect


def collect(*, tables=collect_tables, correlation=inspect):
    pid = os.getpid()
    checks = {str(family): {"table_observed": False,
                            "descriptor_scan_available": False}
              for family in (4, 6)}
    try:
        batch = tables((pid,))
        for family in (4, 6):
            rows = [o for o in batch.observations if o.family == family]
            checks[str(family)]["table_observed"] = (
                len(rows) == 1 and rows[0].identity.pid == pid
                and (pid, family) not in batch.unavailable)
    except (OSError, ValueError):
        pass
    try:
        report = correlation((pid,))
        for family in (4, 6):
            checks[str(family)]["descriptor_scan_available"] = (
                (pid, family) not in report.unavailable
                and all(c.identity.pid == pid for c in report.candidates))
    except (OSError, ValueError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["own PID; namespace-wide tables",
                            "no connections created",
                            "no positive socket or peer proof",
                            "no traffic, ownership or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
