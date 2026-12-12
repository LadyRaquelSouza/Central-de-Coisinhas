"""Phase-aware risk exploration; never a transaction simulation or permission."""
from collections import defaultdict, deque
from dataclasses import dataclass
from .core import Action, Runtime
from .relation_graph import Graph, Node, MAX_NODES
from .relation_impact import analyze, INVERSE


@dataclass(frozen=True, order=True)
class Phase:
    node: Node
    kind: str


@dataclass(frozen=True, order=True)
class PhaseLink:
    source: Phase
    effect: str
    target: Phase


@dataclass(frozen=True)
class PhaseImpact:
    phases: tuple[Phase, ...]
    links: tuple[PhaseLink, ...]
    states: tuple[tuple[Node, Runtime], ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def explore(graph: Graph, target: Node, action: Action,
            states: tuple[tuple[Node, Runtime], ...] = ()) -> PhaseImpact:
    """Keep context terminal; preserve possible mixed effects despite state hints.

    State observations annotate risks, never suppress them. Restart seeds
    a distinct restart phase, expanded into potential start and stop effects.
    """
    baseline = analyze(graph, target, action)
    aliases = dict(graph.aliases)
    nodes = set(graph.nodes)
    if not isinstance(states, tuple) or len(states) > MAX_NODES:
        raise ValueError("Invalid state observations")
    known = {}
    for pair in states:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("Invalid state pair")
        node, state = pair
        if not isinstance(node, Node) or not isinstance(state, Runtime):
            raise ValueError("Invalid state observation")
        node = aliases.get(node, node)
        if node not in nodes or node in known:
            raise ValueError("Unknown or duplicate state identity")
        known[node] = state
    adjacency = defaultdict(set)

    def add(a, phase, effect, b, destination):
        source = Phase(a, phase)
        adjacency[source].add(PhaseLink(source, effect, Phase(b, destination)))

    # A restart is distinct from a stop caused by conflict or propagation.
    # Expand only explicitly reached restart phases, not arbitrary stops.
    for node in nodes | {baseline.target}:
        add(node, "restart", "restart-stop-phase", node, "stop")
        add(node, "restart", "restart-start-phase", node, "start")

    for edge in graph.edges:
        a, b, kind = edge.source, edge.target, edge.kind
        if kind in INVERSE:
            a, b, kind = b, a, INVERSE[kind]
        if kind == "Before":
            continue
        for x, y in ((a, b), (b, a)):
            add(x, "startup", "startup-context", y, "context")
        if kind in ("Requires", "Wants", "BindsTo", "Upholds"):
            add(a, "start", "potential-start:" + kind, b, "start")
        if kind == "Requisite":
            add(a, "start", "prerequisite-check", b, "context")
        if kind == "Conflicts":
            add(a, "start", "potential-conflict-stop", b, "stop")
            add(b, "start", "potential-conflict-stop", a, "stop")
        if kind in ("Requires", "BindsTo", "PartOf"):
            add(b, "stop", "potential-dependent-stop:" + kind, a, "stop")
        if kind in ("Requires", "BindsTo", "PartOf"):
            add(b, "restart", "potential-dependent-restart:" + kind, a, "restart")
        if kind == "PropagatesStopTo":
            add(a, "stop", "potential-stop-propagation", b, "stop")
        if kind in ("Wants", "Requisite"):
            add(b, "stop", "dependent-context:" + kind, a, "context")
        if kind == "Upholds":
            add(b, "stop", "upholder-context", a, "context")
            add(b, "stop", "potential-reactivation", b, "start")
        if kind == "Triggers":
            for phase in ("start", "stop"):
                add(a, phase, "activation-context", b, "context")
                add(b, phase, "activation-context", a, "context")
    seeds = {
        Action.START: ("start",), Action.STOP: ("stop",),
        Action.RESTART: ("restart",), Action.ENABLE: ("startup",),
        Action.DISABLE: ("startup",),
    }
    seen = {Phase(baseline.target, phase) for phase in seeds[action]}
    pending = deque(sorted(seen))
    links = set()
    while pending:
        for link in adjacency.get(pending.popleft(), ()):
            links.add(link)
            if link.target not in seen:
                seen.add(link.target)
                pending.append(link.target)
    relevant = {p.node for p in seen}
    issues = list(baseline.issues)
    if any(known.get(n) not in (Runtime.ACTIVE, Runtime.INACTIVE, Runtime.FAILED)
           for n in relevant):
        issues.append("phase-states-incomplete-or-unstable")
    issues.extend(("phase-state-freshness-unverified", "restart-job-semantics-unresolved",
                   "phase-order-and-jobs-unresolved"))
    return PhaseImpact(tuple(sorted(seen)), tuple(sorted(links)),
                       tuple(sorted((n, known.get(n, Runtime.UNKNOWN)) for n in relevant)),
                       tuple(dict.fromkeys(issues)))
