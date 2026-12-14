"""Explicit selection and partial coverage; never certify absence of usage."""
from dataclasses import dataclass
from enum import Enum
from .consumer_evidence import Coverage
from .relation_graph import Node
from .dbus_context import Scope, valid_name, DRIVER
from .process_identity import validate_pid, MAX_SELECTION
from . import tcp_correlation, unix_diag_correlation, dbus_processes, cgroup_units
from .cgroup_context import MembershipBatch
from .declared_consumers import DeclaredConsumers


class Source(str, Enum):
    TCP = "tcp"
    UNIX = "unix"
    DBUS = "dbus"
    MEMBERSHIP = "membership"
    UNITS = "units"
    DECLARED = "declared"
    APPLICATION = "application"


@dataclass(frozen=True)
class Selection:
    pids: tuple[int, ...] = ()
    units: tuple[Node, ...] = ()
    bus_scope: Scope | None = None
    bus_names: tuple[str, ...] = ()

    def __post_init__(self):
        for values in (self.pids, self.units, self.bus_names):
            if not isinstance(values, tuple) or len(values) > MAX_SELECTION:
                raise ValueError("Invalid selection size")
        for pid in self.pids:
            validate_pid(pid)
        if any(not isinstance(n, Node) for n in self.units):
            raise ValueError("Invalid unit selection")
        if any(not valid_name(n) or n == DRIVER for n in self.bus_names):
            raise ValueError("Invalid bus selection")
        if any(len(set(v)) != len(v) for v in (self.pids, self.units, self.bus_names)):
            raise ValueError("Duplicate selection")
        if self.bus_scope is not None and not isinstance(self.bus_scope, Scope):
            raise ValueError("Invalid bus scope")
        if bool(self.bus_names) != (self.bus_scope is not None):
            raise ValueError("Bus scope and names must be selected together")


@dataclass(frozen=True)
class Entry:
    source: Source
    status: Coverage
    selected: int | None
    explicit_failures: int
    positive_records: int
    issues: tuple[str, ...]


@dataclass(frozen=True)
class Report:
    entries: tuple[Entry, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(selection: Selection | None, *, tcp=None, unix=None, bus=None,
           processes=None, units=None, declared=None) -> Report:
    """Summarize supplied reports without interpreting zero records as absence.

    Selection describes intent, not successful collection. Missing selection
    remains unknown; failure counts are explicit only, not a completeness ratio.
    """
    if selection is not None and not isinstance(selection, Selection):
        raise ValueError("Invalid coverage selection")
    for value, cls in ((tcp, tcp_correlation.Correlation),
                       (unix, unix_diag_correlation.Correlation),
                       (bus, dbus_processes.Collection),
                       (processes, MembershipBatch),
                       (units, cgroup_units.UnitCgroupBatch),
                       (declared, DeclaredConsumers)):
        if value is not None and not isinstance(value, cls):
            raise ValueError("Invalid coverage source")
    entries = []

    def add(source, report, selected, failures, records, unavailable=False):
        issues = ["coverage-incomplete", "coverage-provenance-unverified"]
        if selected is None:
            issues.append("coverage-selection-unknown")
        if report is None:
            status = Coverage.NOT_INSPECTED if selected == 0 else Coverage.UNAVAILABLE
            issues.append("coverage-report-not-supplied")
        else:
            status = Coverage.UNAVAILABLE if unavailable else Coverage.PARTIAL
            if selected == 0:
                issues.append("coverage-report-without-selection")
            if failures:
                issues.append("coverage-explicit-failures")
            if not records:
                issues.append("coverage-no-positive-records-not-absence")
            issues.extend(report.issues)
        entries.append(Entry(source, status, selected, failures, records,
                             tuple(dict.fromkeys(issues))))

    pids = None if selection is None else set(selection.pids)
    names = None if selection is None else set(selection.bus_names)
    nodes = None if selection is None else set(selection.units)
    for source, report in ((Source.TCP, tcp), (Source.UNIX, unix)):
        expected = None if pids is None else len(pids)*(2 if source is Source.TCP else 1)
        failed = set(report.unavailable) if report is not None else set()
        if pids is not None:
            allowed = ({(p, f) for p in pids for f in (4, 6)}
                       if source is Source.TCP else pids)
            if failed - allowed or (report is not None and
                    any(c.identity.pid not in pids for c in report.candidates)):
                raise ValueError("Socket report outside selection")
        count = len(report.candidates) if report is not None else 0
        add(source, report, expected, len(failed), count,
            expected is not None and expected > 0 and len(failed) == expected and not count)
    if bus is not None and selection is not None:
        if (bus.scope is not selection.bus_scope or set(bus.unavailable)-names
                or any(c.name not in names for c in bus.candidates)):
            raise ValueError("Bus report outside selection")
    add(Source.DBUS, bus, None if names is None else len(names),
        len(set(bus.unavailable)) if bus else 0, len(bus.candidates) if bus else 0,
        bus is not None and bus.bus_id is None)
    if processes is not None and pids is not None:
        if set(processes.unavailable)-pids or any(
                p.identity.pid not in pids for p in processes.observations):
            raise ValueError("Membership report outside selection")
    failed = len(set(processes.unavailable)) if processes else 0
    count = len(processes.observations) if processes else 0
    add(Source.MEMBERSHIP, processes, None if pids is None else len(pids), failed, count,
        pids is not None and bool(pids) and failed == len(pids) and not count)
    # Unit collection reports canonical identities, while selection may contain
    # aliases. Do not infer failures or equality from count differences.
    add(Source.UNITS, units, None if nodes is None else len(nodes), 0,
        len(units.observations) if units else 0)
    add(Source.DECLARED, declared, None, 0, len(declared.links) if declared else 0)
    add(Source.APPLICATION, None, 0, 0, 0)
    return Report(tuple(entries))
