"""Direct declared dependency context, not evidence of live consumption."""
from dataclasses import dataclass
from .core import Action
from .relation_graph import Graph, Node
from .relation_impact import analyze, INVERSE

DEPENDENCIES = frozenset(("Requires", "Wants", "Requisite", "BindsTo", "PartOf"))


@dataclass(frozen=True, order=True)
class DeclaredLink:
    provider: Node
    consumer: Node
    relation: str


@dataclass(frozen=True)
class DeclaredConsumers:
    target: Node
    links: tuple[DeclaredLink, ...]
    issues: tuple[str, ...]

    @property
    def consumers(self) -> tuple[Node, ...]:
        return tuple(sorted({link.consumer for link in self.links
                             if link.consumer != self.target}))

    @property
    def safe_for_mutation(self) -> bool:
        return False


def derive(graph: Graph, target: Node) -> DeclaredConsumers:
    """Extract direct relations only, retaining their normalized types.

    Graphs carry no collection timestamps. Do not manufacture time-stamped
    ConsumerEvidence or infer live usage from these declarations.
    """
    baseline = analyze(graph, target, Action.STOP)
    target = baseline.target
    aliases = dict(graph.aliases)
    observed = set(graph.observed)
    links = set()
    issues = list(baseline.issues)
    for edge in graph.edges:
        consumer, provider, kind = edge.source, edge.target, edge.kind
        if kind in INVERSE:
            consumer, provider, kind = provider, consumer, INVERSE[kind]
        if kind not in DEPENDENCIES:
            continue
        consumer = aliases.get(consumer, consumer)
        provider = aliases.get(provider, provider)
        if provider != target:
            continue
        links.add(DeclaredLink(provider, consumer, kind))
        if consumer == provider:
            issues.append("declared-consumer-self-relation")
        if consumer not in observed or provider not in observed:
            issues.append("declared-consumer-identity-incomplete")
    issues.extend(("declared-consumer-coverage-incomplete",
                   "declared-consumer-graph-freshness-unverified",
                   "declared-consumer-live-use-unverified"))
    if not links:
        issues.append("declared-consumer-no-links-not-proof-of-absence")
    return DeclaredConsumers(target, tuple(sorted(links)),
                             tuple(dict.fromkeys(issues)))
