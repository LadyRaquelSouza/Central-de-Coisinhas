"""Explicit local UNIX socketpair probe; no filesystem socket or network traffic."""
import json
import os
import socket
from .unix_endpoints import collect as collect_tables
from .unix_correlation import inspect


def collect(*, tables=collect_tables, correlation=inspect):
    pid = os.getpid()
    checks = {"socketpair_created": False, "table_observed": False,
              "descriptor_scan_available": False, "both_candidates_observed": False}
    try:
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        with left, right:
            checks["socketpair_created"] = True
            expected = {(s.fileno(), os.fstat(s.fileno()).st_ino) for s in (left, right)}
            try:
                batch = tables((pid,))
                checks["table_observed"] = (len(batch.observations) == 1
                    and batch.observations[0].identity.pid == pid
                    and not batch.unavailable)
            except (OSError, ValueError):
                pass
            try:
                report = correlation((pid,))
                checks["descriptor_scan_available"] = (not report.unavailable
                    and all(c.identity.pid == pid for c in report.candidates))
                observed = {(c.descriptor, c.row.inode) for c in report.candidates
                            if c.identity.pid == pid and c.row.socket_type == socket.SOCK_STREAM}
                checks["both_candidates_observed"] = (
                    checks["descriptor_scan_available"] and expected <= observed)
            except (OSError, ValueError):
                pass
    except (OSError, ValueError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["own PID; temporary unnamed UNIX socketpair",
                            "namespace-wide tables; separate observations",
                            "descriptor candidates only; no peer proof",
                            "no traffic, ownership or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
