"""Passive own-process consolidation with explicit partial coverage."""
import json
import os
from time import monotonic_ns
from . import tcp_correlation, unix_diag_correlation, cgroup_context
from .communication_context import review
from .source_coverage import Selection, Source
from .consumer_evidence import Coverage


def collect(*, tcp_reader=tcp_correlation.inspect,
            unix_reader=unix_diag_correlation.inspect,
            membership_reader=cgroup_context.collect):
    checks = {"tcp_available": False, "unix_available": False,
              "membership_observed": False, "context_reviewed": False,
              "coverage_preserved": False, "unselected_sources_preserved": False}
    try:
        pid = os.getpid()
        selected = (pid,)
        tcp = tcp_reader(selected)
        unix = unix_reader(selected)
        membership = membership_reader(selected)
        checks["tcp_available"] = not tcp.unavailable
        checks["unix_available"] = not unix.unavailable
        checks["membership_observed"] = (not membership.unavailable
            and len(membership.observations) == 1
            and membership.observations[0].identity.pid == pid)
        context = review(monotonic_ns(), tcp=tcp, unix=unix, processes=membership,
                         selection=Selection(pids=selected))
        checks["context_reviewed"] = (context.tcp is not None and context.unix is not None
                                      and not context.safe_for_mutation)
        entries = {e.source: e for e in context.coverage.entries}
        checks["coverage_preserved"] = (
            all(entries[s].status is Coverage.PARTIAL and entries[s].explicit_failures == 0
                for s in (Source.TCP, Source.UNIX, Source.MEMBERSHIP))
            and entries[Source.TCP].selected == 2
            and entries[Source.UNIX].selected == entries[Source.MEMBERSHIP].selected == 1)
        checks["unselected_sources_preserved"] = (
            context.dbus is None and context.cgroups is None and context.declared is None
            and all(entries[s].status is Coverage.NOT_INSPECTED
                    for s in (Source.DBUS, Source.UNITS, Source.APPLICATION))
            and entries[Source.DECLARED].status is Coverage.UNAVAILABLE)
    except (OSError, ValueError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["own PID; passive selected sources only",
                            "separate observations; partial coverage",
                            "no unit attribution or positive peer requirement",
                            "no consumption proof or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
