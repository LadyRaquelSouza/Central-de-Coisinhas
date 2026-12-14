"""Bounded unit cgroup observations and contextual path correlation."""
from dataclasses import dataclass
from time import monotonic_ns
import subprocess
from .core import Action
from .relation_graph import Graph, Node
from .relation_impact import analyze
from .state_collector import arguments, parse, PROPERTIES, MAX_SELECTION
from .diagnostics import bounded_query, MAX_OUTPUT
from .cgroup_context import MembershipBatch, Membership, parse_membership
from .consumer_evidence import Consumer
from .state_evidence import MAX_AGE_NS


@dataclass(frozen=True)
class UnitCgroup:
    node: Node
    path: bytes
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class UnitCgroupBatch:
    observations: tuple[UnitCgroup, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


@dataclass(frozen=True)
class Match:
    identity: Consumer
    node: Node
    exact: bool
    membership_interval: tuple[int, int] | None = None
    unit_interval: tuple[int, int] | None = None


@dataclass(frozen=True)
class Correlation:
    matches: tuple[Match, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def valid_path(path):
    if not isinstance(path, bytes) or path == b"/" or b"\n" in path:
        raise ValueError("Invalid unit cgroup path")
    if parse_membership(b"0::" + path) != path:
        raise ValueError("Ambiguous path")
    return path


def collect(graph: Graph, selected: tuple[Node, ...], runner=bounded_query,
            clock=monotonic_ns) -> UnitCgroupBatch:
    if (not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION
            or any(not isinstance(n, Node) for n in selected)):
        raise ValueError("Invalid selection")
    analyze(graph, selected[0], Action.START)
    aliases = dict(graph.aliases)
    owners = tuple(aliases.get(n, n) for n in selected)
    if len(set(owners)) != len(owners) or not set(owners) <= set(graph.observed):
        raise ValueError("Selection not uniquely observed")
    commands = tuple((*arguments(n)[:-2], "--property=ControlGroup", "--", n.name)
                     for n in selected)
    names_by_owner = {}
    for name, owner in graph.aliases:
        names_by_owner.setdefault(owner, set()).add(name)
    observations, issues = [], list(graph.issues)
    for node, owner, argv in zip(selected, owners, commands):
        try:
            started = clock()
            result = runner(argv)
            finished = clock()
            if (type(started) is not int or type(finished) is not int
                    or not 0 <= started <= finished or result.returncode != 0
                    or len(result.stdout.encode("utf-8")) > MAX_OUTPUT):
                raise ValueError("Query unavailable")
            values = {}
            for line in result.stdout.splitlines():
                if not line:
                    continue
                key, sep, value = line.partition("=")
                if not sep or key in values:
                    raise ValueError("Invalid property")
                values[key] = value
            if set(values) != {*PROPERTIES, "ControlGroup"}:
                raise ValueError("Incomplete properties")
            path = valid_path(values.pop("ControlGroup").encode("utf-8"))
            if b"\xef\xbf\xbd" in path or b"\\" in path:
                raise ValueError("Ambiguous path encoding")
            canonical, names, _ = parse(node, "\n".join(k+"="+v for k,v in values.items()))
            if canonical != owner or names != names_by_owner.get(owner, set()) | {owner}:
                issues.append("unit-cgroup-identity-drift")
                continue
            observations.append(UnitCgroup(owner, path, started, finished))
        except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
            issues.append("unit-cgroup-query-unavailable")
    issues.extend(("unit-cgroup-coverage-partial", "unit-cgroup-domain-unverified"))
    return UnitCgroupBatch(tuple(observations), tuple(dict.fromkeys(issues)))


def intervals_recent(intervals, now_ns):
    """Validate original intervals, never substitute the review timestamp."""
    if type(now_ns) is not int or now_ns < 0:
        raise ValueError("Invalid reference time")
    valid = True
    for interval in intervals:
        if interval is None:
            valid = False
            continue
        if (not isinstance(interval, tuple) or len(interval) != 2
                or any(type(v) is not int for v in interval)
                or not 0 <= interval[0] <= interval[1]):
            raise ValueError("Invalid observation interval")
        if interval[1] > now_ns or now_ns-interval[0] > MAX_AGE_NS:
            valid = False
    return valid


def correlate(processes: MembershipBatch, units: UnitCgroupBatch,
              now_ns: int) -> Correlation:
    """Keep all recent path candidates, never choose an owner by depth."""
    if (not isinstance(processes, MembershipBatch) or not isinstance(units, UnitCgroupBatch)
            or type(now_ns) is not int or now_ns < 0
            or len(processes.observations) > MAX_SELECTION
            or len(units.observations) > MAX_SELECTION):
        raise ValueError("Invalid correlation input")
    issues = list(dict.fromkeys((*processes.issues, *units.issues)))

    def recent(item):
        if (type(item.started_ns) is not int or type(item.finished_ns) is not int
                or not 0 <= item.started_ns <= item.finished_ns):
            raise ValueError("Invalid observation interval")
        if item.finished_ns > now_ns or now_ns-item.started_ns > MAX_AGE_NS:
            issues.append("cgroup-correlation-time-unverified")
            return False
        return True

    candidates = []
    seen = set()
    for unit in units.observations:
        if not isinstance(unit, UnitCgroup) or not isinstance(unit.node, Node):
            raise ValueError("Invalid unit observation")
        valid_path(unit.path)
        if unit.node in seen:
            raise ValueError("Duplicate unit observation")
        seen.add(unit.node)
        if recent(unit):
            candidates.append(unit)
    matches = []
    seen_pids = set()
    for process in processes.observations:
        if not isinstance(process, Membership) or not isinstance(process.identity, Consumer):
            raise ValueError("Invalid process observation")
        if process.identity.pid in seen_pids:
            raise ValueError("Duplicate process observation")
        seen_pids.add(process.identity.pid)
        if process.path != b"/":
            valid_path(process.path)
        if not recent(process):
            continue
        found = [Match(process.identity, u.node, process.path == u.path,
                       (process.started_ns, process.finished_ns),
                       (u.started_ns, u.finished_ns))
                 for u in candidates if process.path == u.path
                 or process.path.startswith(u.path+b"/")]
        if len(found) > 1:
            issues.append("cgroup-correlation-multiple-candidates")
        if not found:
            issues.append("cgroup-correlation-no-match")
        matches.extend(found)
    issues.extend(("cgroup-correlation-domain-unverified",
                   "cgroup-correlation-ownership-unverified",
                   "cgroup-correlation-not-consumption-proof",
                   "cgroup-correlation-coverage-incomplete"))
    return Correlation(tuple(matches), tuple(dict.fromkeys(issues)))
