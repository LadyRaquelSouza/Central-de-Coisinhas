"""Pure state evidence review; timestamps and provenance are not authenticated."""
from dataclasses import dataclass
from .core import Runtime
from .relation_graph import Graph, Node, MAX_NODES
from .relation_impact import analyze
from .core import Action

MAX_AGE_NS = 30_000_000_000


@dataclass(frozen=True)
class StateEvidence:
    requested: Node
    canonical: Node
    runtime: Runtime
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class StateReview:
    states: tuple[tuple[Node, Runtime], ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(graph: Graph, evidence: tuple[StateEvidence, ...],
           now_ns: int) -> StateReview:
    """Review supplied monotonic timestamps in an assumed common clock domain.

    Missing, conflicting or stale evidence never supplies a stable state.
    No authentication, live queries, clock-domain proof or atomicity.
    """
    if not isinstance(graph, Graph):
        raise ValueError("Invalid graph")
    if type(now_ns) is not int or now_ns < 0:
        raise ValueError("Invalid reference time")
    if not isinstance(evidence, tuple) or len(evidence) > MAX_NODES:
        raise ValueError("Invalid evidence batch")
    # Reuse existing graph validation even for an empty graph.
    from .core import Scope
    analyze(graph, Node(Scope.USER, "validation.service"), Action.START)
    nodes = set(graph.nodes)
    observed = set(graph.observed)
    aliases = dict(graph.aliases)
    accepted = {}
    seen = set()
    rejected = set()
    issues = list(graph.issues)
    for item in evidence:
        if (not isinstance(item, StateEvidence)
                or not isinstance(item.requested, Node)
                or not isinstance(item.canonical, Node)
                or not isinstance(item.runtime, Runtime)
                or type(item.started_ns) is not int
                or type(item.finished_ns) is not int
                or not 0 <= item.started_ns <= item.finished_ns):
            raise ValueError("Invalid state evidence")
        expected = aliases.get(item.requested, item.requested)
        if expected not in nodes or expected not in observed or item.canonical != expected:
            issues.append("state-identity-unverified")
            rejected.update(n for n in (expected, item.canonical) if n in nodes)
            continue
        if expected in seen:
            issues.append("state-duplicate-evidence")
            rejected.add(expected)
        seen.add(expected)
        if item.finished_ns > now_ns:
            issues.append("state-future-observation")
            rejected.add(expected)
        elif now_ns - item.started_ns > MAX_AGE_NS:
            issues.append("state-stale-observation")
            rejected.add(expected)
        elif item.runtime not in (Runtime.ACTIVE, Runtime.INACTIVE, Runtime.FAILED):
            issues.append("state-unstable-or-unavailable")
            rejected.add(expected)
        else:
            accepted[expected] = item.runtime
    states = tuple((node, Runtime.UNKNOWN if node in rejected
                    else accepted.get(node, Runtime.UNKNOWN))
                   for node in sorted(nodes))
    if any(state is Runtime.UNKNOWN for _, state in states):
        issues.append("state-coverage-incomplete")
    issues.extend(("state-source-unauthenticated", "state-clock-domain-unverified",
                   "state-atomicity-unverified"))
    return StateReview(states, tuple(dict.fromkeys(issues)))
