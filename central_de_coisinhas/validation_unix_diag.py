"""Opt-in structured UNIX_DIAG probe with an unnamed local socketpair."""
import json
import os
import socket
from .unix_diag_transport import collect as collect_dump
from .unix_diag_correlation import inspect


def collect(*, dump_reader=collect_dump, correlation=inspect):
    checks = {"socketpair_created": False, "dump_complete": False,
              "descriptor_scan_available": False, "both_candidates_observed": False}
    try:
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        with left, right:
            checks["socketpair_created"] = True
            pid = os.getpid()
            expected = {(s.fileno(), os.fstat(s.fileno()).st_ino) for s in (left, right)}

            def observed_dump():
                dump = dump_reader()
                checks["dump_complete"] = dump.complete is True
                return dump

            report = correlation((pid,), dump_reader=observed_dump)
            checks["descriptor_scan_available"] = (checks["dump_complete"]
                and not report.unavailable
                and all(c.identity.pid == pid for c in report.candidates))
            observed = {(c.descriptor, c.row.inode) for c in report.candidates
                        if c.identity.pid == pid and c.row.socket_type == socket.SOCK_STREAM}
            checks["both_candidates_observed"] = (
                checks["descriptor_scan_available"] and expected <= observed)
    except (OSError, ValueError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["own PID; temporary unnamed UNIX socketpair",
                            "bounded kernel dump; separate observations",
                            "descriptor candidates only; no peer review",
                            "no traffic, ownership or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
