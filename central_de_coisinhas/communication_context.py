"""Consolidate descriptive evidence without inventing consumer direction."""
from dataclasses import dataclass
from . import tcp_peers, unix_diag_peers, dbus_units, cgroup_units
from . import tcp_correlation, unix_diag_correlation, dbus_processes
from .cgroup_context import MembershipBatch
from .declared_consumers import DeclaredConsumers
from . import source_coverage


@dataclass(frozen=True)
class Context:
    tcp: tcp_peers.PeerReview | None
    unix: unix_diag_peers.PeerReview | None
    dbus: dbus_units.Review | None
    cgroups: cgroup_units.Correlation | None
    declared: DeclaredConsumers | None
    reviewed_ns: int
    issues: tuple[str, ...]
    coverage: source_coverage.Report | None = None

    @property
    def safe_for_mutation(self):
        return False


def review(now_ns: int, *, tcp: tcp_correlation.Correlation | None = None,
           unix: unix_diag_correlation.Correlation | None = None,
           bus: dbus_processes.Collection | None = None,
           processes: MembershipBatch | None = None,
           units: cgroup_units.UnitCgroupBatch | None = None,
           declared: DeclaredConsumers | None = None,
           selection: source_coverage.Selection | None = None) -> Context:
    """Re-review source observations at one reference time; retain typed results.

    No inference across sources, no new evidence timestamps, no direction
    of actual consumption. None means unavailable or not supplied, not empty.
    Declared links have no observation timestamp and remain separate.
    """
    if type(now_ns) is not int or now_ns < 0:
        raise ValueError("Invalid reference time")
    for value, cls in ((tcp, tcp_correlation.Correlation),
                       (unix, unix_diag_correlation.Correlation),
                       (bus, dbus_processes.Collection),
                       (processes, MembershipBatch),
                       (units, cgroup_units.UnitCgroupBatch),
                       (declared, DeclaredConsumers)):
        if value is not None and not isinstance(value, cls):
            raise ValueError("Invalid evidence source")
    coverage = source_coverage.review(selection, tcp=tcp, unix=unix, bus=bus,
                                      processes=processes, units=units, declared=declared)
    issues = ["communication-context-coverage-incomplete",
              "communication-context-domain-unverified",
              "communication-context-simultaneity-unverified",
              "communication-context-no-consumption-direction",
              "communication-context-not-mutation-authorization"]
    tcp_result = tcp_peers.review(tcp, now_ns) if tcp is not None else None
    unix_result = unix_diag_peers.review(unix, now_ns) if unix is not None else None
    cgroup_result = None
    dbus_result = None
    if processes is not None and units is not None:
        cgroup_result = cgroup_units.correlate(processes, units, now_ns)
        if bus is not None:
            dbus_result = dbus_units.review(bus, processes, units, now_ns)
    for name, result in (("tcp", tcp_result), ("unix", unix_result),
                         ("dbus", dbus_result), ("cgroups", cgroup_result),
                         ("declared", declared)):
        if result is None:
            issues.append("communication-context-"+name+"-unavailable-or-not-supplied")
        else:
            issues.extend(result.issues)
    # Keep diagnostics even when a source cannot be correlated.
    for source in (bus, processes, units):
        if source is not None:
            issues.extend(source.issues)
    if declared is not None:
        issues.append("communication-context-declared-freshness-unverified")
    return Context(tcp_result, unix_result, dbus_result, cgroup_result,
                   declared, now_ns, tuple(dict.fromkeys(issues)), coverage)
