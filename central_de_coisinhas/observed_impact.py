"""Read-only orchestration of impact analysis and state evidence."""
from dataclasses import dataclass
from time import monotonic_ns
from .core import Action
from .relation_graph import Graph, Node
from .combined_impact import CombinedImpact, combine
from .state_collector import StateBatch, collect, MAX_SELECTION, arguments
from .state_evidence import StateReview, review
from .diagnostics import bounded_query


@dataclass(frozen=True)
class ObservedImpact:
    impact: CombinedImpact
    batch: StateBatch
    review: StateReview
    reviewed_ns: int
    selected: tuple[Node, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self) -> bool:
        return False


def inspect(graph: Graph, target: Node, action: Action,
            selected: tuple[Node, ...], runner=bounded_query,
            clock=monotonic_ns) -> ObservedImpact:
    """Inspect only explicitly selected relevant units, never expand queries.

    Recompute the combined view after review. Missing observations remain
    unknown. Preserve collection, review and impact diagnostics separately
    and in the aggregate. No cached state inputs or execution permission.
    """
    initial = combine(graph, target, action)
    relevant = {item.node for item in initial.units}
    aliases = dict(graph.aliases)
    observed = set(graph.observed)
    if (not isinstance(selected, tuple) or len(selected) > MAX_SELECTION
            or any(not isinstance(n, Node) for n in selected)):
        raise ValueError("Invalid selection")
    owners = tuple(aliases.get(n, n) for n in selected)
    if len(set(owners)) != len(owners) or not set(owners) <= relevant & observed:
        raise ValueError("Selection must contain unique observed relevant units")
    # Validate the entire request before any external query.
    for node in selected:
        arguments(node)
    batch = (collect(graph, selected, runner=runner, clock=clock) if selected
             else StateBatch((), ("state-collection-not-requested",)))
    now = clock()
    reviewed = review(graph, batch.observations, now)
    impact = combine(graph, target, action, reviewed.states)
    issues = list(dict.fromkeys((*batch.issues, *reviewed.issues, *impact.issues)))
    if relevant - set(owners):
        issues.append("observed-impact-selection-incomplete")
    if any(item.finished_ns > now for item in batch.observations):
        issues.append("observed-impact-clock-reversal")
    issues.append("observed-impact-graph-freshness-unverified")
    return ObservedImpact(impact, batch, reviewed, now, selected,
                          tuple(dict.fromkeys(issues)))
