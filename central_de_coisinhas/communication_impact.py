"""Keep potential graph impact and descriptive communication context separate."""
from dataclasses import dataclass
from .core import Action, Runtime
from .relation_graph import Graph, Node
from .combined_impact import CombinedImpact, combine
from .communication_context import Context
from .target_communication import Projection, project


@dataclass(frozen=True)
class ContextualUnit:
    node: Node
    graph_affected: bool
    tcp_association: bool
    unix_association: bool


@dataclass(frozen=True)
class Review:
    impact: CombinedImpact
    communication: Projection | None
    contextual_units: tuple[ContextualUnit, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(graph: Graph, target: Node, action: Action, now_ns: int,
           context: Context | None = None,
           states: tuple[tuple[Node, Runtime], ...] = ()) -> Review:
    """Recompute graph impact; annotate direct peer context independently.

    No new graph edges, recursive expansion or directional consumer claims.
    D-Bus names and membership remain attached to the target projection.
    Old projections cannot be refreshed; callers must review sources anew.
    """
    if type(now_ns) is not int or now_ns < 0:
        raise ValueError("Invalid review reference")
    if context is not None and not isinstance(context, Context):
        raise ValueError("Invalid communication context")
    impact = combine(graph, target, action, states)
    issues = list(impact.issues)
    projection = None
    if context is None:
        issues.append("communication-impact-context-not-supplied")
    elif context.reviewed_ns != now_ns:
        issues.extend(context.issues)
        issues.append("communication-impact-reference-mismatch")
    else:
        projection = project(context, impact.target, now_ns)
        issues.extend(projection.issues)
    tcp, unix = set(), set()
    if projection is not None:
        for items, found in ((projection.tcp, tcp), (projection.unix, unix)):
            for item in items or ():
                # Only the opposite endpoint is peer context. Alternative
                # units on the target side alone are not remote endpoints.
                if impact.target in item.left_units:
                    found.update(item.right_units)
                if impact.target in item.right_units:
                    found.update(item.left_units)
    tcp.discard(impact.target)
    unix.discard(impact.target)
    affected = set(impact.affected)
    if (tcp | unix) - set(graph.observed):
        issues.append("communication-impact-peer-outside-observed-graph")
    rows = tuple(ContextualUnit(node, node in affected, node in tcp, node in unix)
                 for node in sorted(affected | tcp | unix))
    issues.extend(("communication-impact-associations-not-dependencies",
                   "communication-impact-coverage-incomplete",
                   "communication-impact-not-transaction-proof"))
    return Review(impact, projection, rows, tuple(dict.fromkeys(issues)))
