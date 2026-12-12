"""Conservative composition of independent descriptive risk views."""
from dataclasses import dataclass
from .core import Action, Runtime
from .relation_graph import Graph, Node
from .relation_impact import Impact, analyze
from .phase_impact import PhaseImpact, explore


@dataclass(frozen=True, order=True)
class UnitImpact:
    node: Node
    broad: bool
    phases: tuple[str, ...]
    runtime: Runtime


@dataclass(frozen=True)
class CombinedImpact:
    target: Node
    action: Action
    units: tuple[UnitImpact, ...]
    broad: Impact
    phased: PhaseImpact
    issues: tuple[str, ...]

    @property
    def affected(self) -> tuple[Node, ...]:
        return tuple(item.node for item in self.units if item.node != self.target)

    @property
    def safe_for_mutation(self) -> bool:
        return False


def combine(graph: Graph, target: Node, action: Action,
            states: tuple[tuple[Node, Runtime], ...] = ()) -> CombinedImpact:
    """Recompute both views from the same inputs; never accept cached reports.

    Broad-only reachability is not proof of an operation. Phase-only
    reachability is retained even when the broad traversal misses it.
    States annotate the union and never remove an affected identity.
    """
    broad = analyze(graph, target, action)
    phased = explore(graph, target, action, states)
    aliases = dict(graph.aliases)
    # explore validates identities, values and duplicate canonical states.
    known = {aliases.get(node, node): state for node, state in states}
    broad_nodes = {broad.target, *broad.affected}
    phases = {}
    for phase in phased.phases:
        phases.setdefault(phase.node, set()).add(phase.kind)
    phase_nodes = set(phases)
    units = tuple(
        UnitImpact(node, node in broad_nodes, tuple(sorted(phases.get(node, ()))),
                   known.get(node, Runtime.UNKNOWN))
        for node in sorted(broad_nodes | phase_nodes)
    )
    issues = list(dict.fromkeys((*broad.issues, *phased.issues)))
    if broad_nodes != phase_nodes:
        issues.append("impact-view-coverage-differs")
    if any(unit.runtime not in (Runtime.ACTIVE, Runtime.INACTIVE, Runtime.FAILED)
           for unit in units):
        issues.append("combined-states-incomplete-or-unstable")
    issues.append("combined-impact-not-transaction-proof")
    return CombinedImpact(broad.target, action, units, broad, phased,
                          tuple(dict.fromkeys(issues)))
