"""Descriptive D-Bus/process/cgroup/unit correlation; never authorize mutation."""
from dataclasses import dataclass
from .dbus_processes import Candidate, Collection
from .dbus_context import Scope, valid_name, valid_bus_id, DRIVER, MAX_SELECTION
from .consumer_evidence import Consumer
from .cgroup_context import MembershipBatch
from .cgroup_units import UnitCgroupBatch, correlate
from .relation_graph import Node
from .state_evidence import MAX_AGE_NS


@dataclass(frozen=True)
class Match:
    scope: Scope
    bus_id: str
    name: str
    unique_name: str
    identity: Consumer
    node: Node
    exact: bool
    dbus_interval: tuple[int, int]
    membership_interval: tuple[int, int]
    unit_interval: tuple[int, int]


@dataclass(frozen=True)
class Review:
    matches: tuple[Match, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(bus: Collection, processes: MembershipBatch,
           units: UnitCgroupBatch, now_ns: int) -> Review:
    if (not isinstance(bus, Collection) or not isinstance(bus.scope, Scope)
            or not isinstance(bus.candidates, tuple)
            or len(bus.candidates) > MAX_SELECTION
            or (bus.bus_id is None and bus.candidates)
            or (bus.bus_id is not None and not valid_bus_id(bus.bus_id))):
        raise ValueError("Invalid D-Bus collection")
    context = correlate(processes, units, now_ns)
    issues = list(bus.issues + context.issues)
    issues.extend(("dbus-unit-domain-unverified",
                   "dbus-unit-simultaneity-unverified",
                   "dbus-unit-ownership-unverified",
                   "dbus-unit-not-consumption-proof",
                   "dbus-unit-coverage-incomplete"))
    if bus.bus_id is None:
        issues.append("dbus-unit-bus-unavailable")
    by_identity = {p.identity: p for p in processes.observations}
    by_node = {u.node: u for u in units.observations}
    names = set()
    owners = {}
    conflicting = set()
    for c in bus.candidates:
        if (not isinstance(c, Candidate) or not isinstance(c.identity, Consumer)
                or not valid_name(c.name) or c.name == DRIVER
                or not valid_name(c.unique_name, True)
                or type(c.started_ns) is not int or type(c.finished_ns) is not int
                or not 0 <= c.started_ns <= c.finished_ns
                or c.name in names):
            raise ValueError("Invalid or duplicate D-Bus candidate")
        names.add(c.name)
        prior = owners.setdefault(c.unique_name, c.identity)
        if prior != c.identity:
            conflicting.add(c.unique_name)
    matches = []
    for c in bus.candidates:
        if c.unique_name in conflicting:
            issues.append("dbus-unit-owner-identity-conflict")
            continue
        if c.finished_ns > now_ns or now_ns-c.started_ns > MAX_AGE_NS:
            issues.append("dbus-unit-time-unverified")
            continue
        found = [m for m in context.matches if m.identity == c.identity]
        if not found:
            issues.append("dbus-unit-no-context-match")
        if len(found) > 1:
            issues.append("dbus-unit-multiple-candidates")
        for m in found:
            p, u = by_identity[m.identity], by_node[m.node]
            # Retain original intervals, never manufacture a shared sample.
            matches.append(Match(bus.scope, bus.bus_id, c.name, c.unique_name,
                                 c.identity, m.node, m.exact,
                                 (c.started_ns, c.finished_ns),
                                 (p.started_ns, p.finished_ns),
                                 (u.started_ns, u.finished_ns)))
    if not matches:
        issues.append("dbus-unit-no-matches-not-proof-of-absence")
    return Review(tuple(matches), tuple(dict.fromkeys(issues)))
