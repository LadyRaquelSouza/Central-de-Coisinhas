"""Explicit read-only state queries; no operational authorization."""
from dataclasses import dataclass
import subprocess
from time import monotonic_ns
from .core import Action, Runtime, Scope
from .diagnostics import bounded_query, MAX_OUTPUT
from .relation_graph import Graph, Node, MAX_ALIASES
from .relation_impact import analyze
from .state_evidence import StateEvidence

MAX_SELECTION = 32
PROPERTIES = ("Id", "Names", "LoadState", "ActiveState")


@dataclass(frozen=True)
class StateBatch:
    observations: tuple[StateEvidence, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def arguments(node):
    if not isinstance(node, Node) or node.name.rpartition(".")[0].endswith("@"):
        raise ValueError("Concrete unit required")
    return ("systemctl", "--user" if node.scope is Scope.USER else "--system",
            "--no-pager", "show", "--all",
            *("--property=" + key for key in PROPERTIES), "--", node.name)


def parse(node, raw):
    arguments(node)
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_OUTPUT:
        raise ValueError("Invalid output")
    values = {}
    for line in raw.splitlines():
        if not line:
            continue
        key, sep, value = line.partition("=")
        if not sep or key not in PROPERTIES or key in values:
            raise ValueError("Unexpected or duplicate property")
        values[key] = value
    if set(values) != set(PROPERTIES) or values["LoadState"] != "loaded":
        raise ValueError("Incomplete or unloaded unit")
    canonical = Node(node.scope, values["Id"])
    names = tuple(Node(node.scope, n) for n in values["Names"].split())
    if (not 1 <= len(names) <= MAX_ALIASES or len(set(names)) != len(names)
            or node not in names or canonical not in names
            or any(n.name.rpartition(".")[2] != node.name.rpartition(".")[2]
                   or n.name.rpartition(".")[0].endswith("@") for n in names)):
        raise ValueError("Unverified unit names")
    runtime = {"active": Runtime.ACTIVE, "inactive": Runtime.INACTIVE,
               "failed": Runtime.FAILED, "activating": Runtime.TRANSITIONING,
               "deactivating": Runtime.TRANSITIONING,
               "reloading": Runtime.TRANSITIONING,
               "refreshing": Runtime.TRANSITIONING}.get(values["ActiveState"], Runtime.UNKNOWN)
    return canonical, frozenset(names), runtime


def collect(graph: Graph, selected: tuple[Node, ...], runner=bounded_query,
            clock=monotonic_ns) -> StateBatch:
    if (not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION
            or any(not isinstance(n, Node) for n in selected)
            or len(set(selected)) != len(selected)):
        raise ValueError("Invalid selection")
    analyze(graph, selected[0], Action.START)
    aliases = dict(graph.aliases)
    observed = set(graph.observed)
    expected = tuple(aliases.get(n, n) for n in selected)
    if not set(expected) <= observed or len(set(expected)) != len(expected):
        raise ValueError("Selection not uniquely observed")
    commands = tuple(arguments(n) for n in selected)
    names_by_owner = {}
    for name, owner in graph.aliases:
        names_by_owner.setdefault(owner, set()).add(name)
    observations, issues = [], list(graph.issues)
    for node, owner, argv in zip(selected, expected, commands):
        try:
            started = clock()
            result = runner(argv)
            finished = clock()
            if (type(started) is not int or type(finished) is not int
                    or not 0 <= started <= finished or result.returncode != 0):
                raise ValueError("Query or clock failed")
            canonical, names, runtime = parse(node, result.stdout)
            expected_names = names_by_owner.get(owner, set()) | {owner}
            if canonical != owner or names != expected_names:
                issues.append("state-collector-identity-drift")
                runtime = Runtime.UNKNOWN
            observations.append(StateEvidence(node, canonical, runtime, started, finished))
        except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
            issues.append("state-collector-query-unavailable")
    if set(expected) != observed:
        issues.append("state-collector-selection-partial")
    issues.append("state-collector-sequential-not-atomic")
    return StateBatch(tuple(observations), tuple(dict.fromkeys(issues)))
