"""Explicit local read-only orchestration; no automatic discovery or authority."""
from dataclasses import dataclass
import subprocess
from time import monotonic_ns
from .core import Action
from .relation_graph import Graph, Node
from .relation_impact import analyze
from .source_coverage import Selection
from . import tcp_correlation, unix_diag_correlation, dbus_processes
from . import cgroup_context, cgroup_units, communication_context, communication_impact
from .declared_consumers import derive
from .state_collector import arguments
from .identity_binding import Binding, review as review_binding
from .relations import UnitRelations
from .boot_clock import BootSample, sample, interval_issues

# Soft batch budget checked between sources and by injected collector clocks.
# Not a hard timeout for procfs reads or subprocess cleanup.
BUDGET_NS = 30_000_000_000


@dataclass(frozen=True)
class Inspection:
    selection: Selection
    started_ns: int
    finished_ns: int
    context: communication_context.Context
    impact: communication_impact.Review
    issues: tuple[str, ...]
    binding: Binding | None = None
    boot_start: BootSample | None = None
    boot_finish: BootSample | None = None
    query_boot_start: BootSample | None = None
    query_boot_finish: BootSample | None = None

    @property
    def safe_for_mutation(self):
        return False


class _BudgetExceeded(RuntimeError):
    pass


def inspect(graph: Graph, target: Node, action: Action, selection: Selection, *,
            clock=monotonic_ns, tcp_reader=tcp_correlation.inspect,
            unix_reader=unix_diag_correlation.inspect,
            bus_reader=dbus_processes.collect,
            membership_reader=cgroup_context.collect,
            unit_reader=cgroup_units.collect,
            identity_observation: UnitRelations | None = None, boot_reader=sample) -> Inspection:
    """Collect only selected PIDs, unit identities and bus names.

    Sequential observations are not atomic. No automatic expansion to PIDs
    discovered through D-Bus or sockets. Reports remain in memory only.
    """
    baseline = analyze(graph, target, action)
    if not isinstance(selection, Selection):
        raise ValueError("Explicit selection required")
    aliases = dict(graph.aliases)
    owners = tuple(aliases.get(n, n) for n in selection.units)
    if len(set(owners)) != len(owners) or not set(owners) <= set(graph.observed):
        raise ValueError("Unit selection must be uniquely observed")
    for node in selection.units:
        arguments(node)
    binding = review_binding(graph, target, identity_observation)
    declared = derive(graph, baseline.target)
    boot_start = boot_reader()
    started = clock()
    if type(started) is not int or started < 0:
        raise ValueError("Invalid clock")
    last = started
    issues = ["inspection-sequential-not-atomic", "inspection-clock-domain-unverified",
              "inspection-budget-not-hard-timeout", "inspection-selection-incomplete"]
    exhausted = False
    clock_invalid = False

    def tick():
        nonlocal last, clock_invalid
        if clock_invalid:
            raise ValueError("Invalid or regressing clock")
        now = clock()
        if type(now) is not int or now < last:
            clock_invalid = True
            raise ValueError("Invalid or regressing clock")
        last = now
        return now

    def bounded_clock():
        nonlocal exhausted
        if exhausted:
            raise _BudgetExceeded("Inspection budget exhausted")
        now = tick()
        if now-started >= BUDGET_NS:
            exhausted = True
            raise _BudgetExceeded("Inspection budget exhausted")
        return now

    def collect(name, enabled, reader, *args):
        nonlocal exhausted
        if not enabled:
            return None
        if exhausted:
            issues.append("inspection-"+name+"-budget-skipped")
            return None
        try:
            bounded_clock()
            result = reader(*args, clock=bounded_clock)
            bounded_clock()
            return result
        except _BudgetExceeded:
            exhausted = True
            issues.append("inspection-"+name+"-budget-exhausted")
        except (OSError, subprocess.SubprocessError):
            # A collector may translate a budget exception into an I/O failure.
            # Recheck even on failure before admitting any later source.
            if exhausted:
                issues.append("inspection-"+name+"-budget-exhausted")
            else:
                try:
                    bounded_clock()
                except _BudgetExceeded:
                    issues.append("inspection-"+name+"-budget-exhausted")
                else:
                    issues.append("inspection-"+name+"-unavailable")
        # ValueError from malformed reports or clock is not silently hidden.
        return None

    tcp = collect("tcp", bool(selection.pids), tcp_reader, selection.pids)
    unix = collect("unix", bool(selection.pids), unix_reader, selection.pids)
    bus = collect("dbus", bool(selection.bus_names), bus_reader,
                  selection.bus_scope, selection.bus_names)
    processes = collect("membership", bool(selection.pids), membership_reader,
                        selection.pids)
    units = collect("units", bool(selection.units), unit_reader, graph, selection.units)
    finished = tick()
    boot_finish = boot_reader()
    boot_issues = interval_issues(boot_start, boot_finish, BUDGET_NS)
    issues.extend("inspection-" + issue for issue in boot_issues)
    if boot_issues:
        # No positive dynamic evidence from a boot interval we cannot check.
        tcp = unix = bus = processes = units = None
    if finished-started >= BUDGET_NS:
        issues.append("inspection-budget-exhausted")
        # A batch that reaches its ceiling is not a fresh combined observation.
        tcp = unix = bus = processes = units = None
    context = communication_context.review(finished, tcp=tcp, unix=unix, bus=bus,
                                           processes=processes, units=units,
                                           declared=declared, selection=selection)
    impact = communication_impact.review(graph, target, action, finished, context)
    issues.extend(binding.issues)
    issues.extend(context.issues)
    issues.extend(impact.issues)
    return Inspection(selection, started, finished, context, impact,
                      tuple(dict.fromkeys(issues)), binding, boot_start, boot_finish)
