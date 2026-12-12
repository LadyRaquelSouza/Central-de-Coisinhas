"""Conservative potential impact, not a systemd transaction simulator."""
from collections import defaultdict, deque
from dataclasses import dataclass
from .core import Action
from .relation_graph import Graph, Node, Edge, MAX_NODES, MAX_EDGES
from .relations import RELATIONS

# Normalize inverse observations to the direction of the original property.
INVERSE = {
    "RequiredBy": "Requires", "WantedBy": "Wants", "RequisiteOf": "Requisite",
    "BoundBy": "BindsTo", "ConsistsOf": "PartOf", "ConflictedBy": "Conflicts",
    "TriggeredBy": "Triggers", "StopPropagatedFrom": "PropagatesStopTo",
    "UpheldBy": "Upholds", "After": "Before",
}


@dataclass(frozen=True, order=True)
class ImpactLink:
    source: Node
    effect: str
    target: Node


@dataclass(frozen=True)
class Impact:
    target: Node
    action: Action
    affected: tuple[Node, ...]
    links: tuple[ImpactLink, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def analyze(graph: Graph, target: Node, action: Action) -> Impact:
    """Traverse potential effects, overapproximating rather than predicting jobs.

    Start/stop propagation and restart phases are deliberately conservative.
    Activation links are risks of future activity, not proof of current use.
    Startup enable/disable has separate semantics and remains unresolved.
    """
    if not isinstance(graph, Graph) or not isinstance(target, Node) or not isinstance(action, Action):
        raise ValueError("Invalid impact input")
    if len(graph.nodes) > MAX_NODES or len(graph.edges) > MAX_EDGES or len(graph.aliases) > MAX_NODES:
        raise ValueError("Graph limit exceeded")
    nodes = set(graph.nodes)
    if len(nodes) != len(graph.nodes) or any(not isinstance(n, Node) for n in nodes):
        raise ValueError("Invalid graph nodes")
    aliases = dict(graph.aliases)
    if len(aliases) != len(graph.aliases) or any(
        not isinstance(a, Node) or not isinstance(b, Node) or a.scope is not b.scope
        or b not in nodes or aliases.get(b, b) != b for a, b in graph.aliases
    ):
        raise ValueError("Invalid graph aliases")
    target = aliases.get(target, target)
    observed = set(graph.observed)
    if not observed <= nodes:
        raise ValueError("Invalid observed nodes")
    issues = list(graph.issues)
    if target not in nodes:
        issues.append("impact-target-unknown")
    if nodes - observed or target not in observed:
        issues.append("impact-observations-incomplete")
    adjacency = defaultdict(set)

    def link(a, effect, b):
        adjacency[a].add(ImpactLink(a, effect, b))

    for edge in graph.edges:
        if (not isinstance(edge, Edge) or edge.kind not in RELATIONS
                or edge.source not in nodes or edge.target not in nodes
                or edge.source.scope is not edge.target.scope):
            raise ValueError("Invalid graph edge")
        a, b, kind = edge.source, edge.target, edge.kind
        if kind in INVERSE:
            a, b, kind = b, a, INVERSE[kind]
        if kind == "Before":
            continue  # ordering alone is not a dependency or impact claim
        if action in (Action.ENABLE, Action.DISABLE):
            # Only flag related context, never infer a startup transaction.
            link(a, "startup-context", b)
            link(b, "startup-context", a)
            continue
        if action in (Action.START, Action.RESTART):
            if kind in ("Requires", "Wants", "BindsTo", "Upholds"):
                link(a, "potential-start:" + kind, b)
            elif kind == "Requisite":
                link(a, "prerequisite-check", b)
            elif kind == "Conflicts":
                link(a, "potential-conflict-stop", b)
                link(b, "potential-conflict-stop", a)
        if action in (Action.STOP, Action.RESTART):
            if kind in ("Requires", "BindsTo", "PartOf"):
                link(b, "potential-dependent-impact:" + kind, a)
            elif kind == "PropagatesStopTo":
                link(a, "potential-stop-propagation", b)
            elif kind in ("Wants", "Requisite"):
                link(b, "dependent-context:" + kind, a)
            elif kind == "Upholds":
                link(b, "potential-reactivation", a)
        if kind == "Triggers":
            link(a, "activation-context", b)
            link(b, "activation-context", a)
        # A start may stop a conflicting unit, and a stop may lead to
        # activation. The full mixed transaction is not modeled here.
    if action in (Action.ENABLE, Action.DISABLE):
        issues.append("startup-effects-unresolved")
    issues.append("mixed-transaction-effects-unresolved")
    issues.append("external-consumers-unverified")
    seen = {target}
    pending = deque((target,))
    links = set()
    while pending:
        node = pending.popleft()
        for item in adjacency.get(node, ()):
            links.add(item)
            if item.target not in seen:
                seen.add(item.target)
                pending.append(item.target)
    return Impact(target, action, tuple(sorted(seen - {target})),
                  tuple(sorted(links)), tuple(dict.fromkeys(issues)))
