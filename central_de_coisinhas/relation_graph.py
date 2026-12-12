"""Consolidate observed systemd identities and typed edges, without authorization."""
from dataclasses import dataclass
from .core import Scope
from .inventory import Inventory, Unit, valid_unit
from .relations import RelationReport, UnitRelations, Relation, RELATIONS

MAX_NODES = 32768
MAX_EDGES = 131072
MAX_OBSERVATIONS = 4096
MAX_ALIASES = 1024


@dataclass(frozen=True, order=True)
class Node:
    scope: Scope
    name: str

    def __post_init__(self):
        if not isinstance(self.scope, Scope) or not valid_unit(self.name):
            raise ValueError("Invalid graph identity")


@dataclass(frozen=True, order=True)
class Edge:
    source: Node
    kind: str
    target: Node


@dataclass(frozen=True)
class Graph:
    nodes: tuple[Node, ...]
    aliases: tuple[tuple[Node, Node], ...]
    edges: tuple[Edge, ...]
    observed: tuple[Node, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def consolidate(inventory: Inventory, report: RelationReport) -> Graph:
    """Keep positive observations; unresolved or contradictory identities block.

    Scopes are independent, relation types/directions are not collapsed, and
    unobserved endpoints remain visible. No inference of graph completeness,
    reverse edges, consumer absence or freshness.
    """
    if not isinstance(inventory, Inventory) or not isinstance(report, RelationReport):
        raise ValueError("Invalid graph inputs")
    if len(inventory.units) > MAX_NODES or len(report.observations) > MAX_OBSERVATIONS:
        raise ValueError("Graph input limit exceeded")
    known = set()
    for unit in inventory.units:
        if not isinstance(unit, Unit):
            raise ValueError("Invalid inventory unit")
        node = Node(unit.scope, unit.name)
        if node in known:
            raise ValueError("Duplicate inventory identity")
        known.add(node)
    issues = list(dict.fromkeys((*inventory.issues, *report.issues)))
    claims, by_canonical, valid = {}, {}, []
    requested = set()
    total_edges = 0
    for obs in report.observations:
        if not isinstance(obs, UnitRelations):
            raise ValueError("Invalid relation observation")
        canonical = Node(obs.scope, obs.canonical)
        request = Node(obs.scope, obs.requested)
        if (not isinstance(obs.aliases, tuple) or not 1 <= len(obs.aliases) <= MAX_ALIASES
                or obs.load_state != "loaded"):
            raise ValueError("Invalid observed identity")
        names = tuple(Node(obs.scope, name) for name in obs.aliases)
        if (canonical not in names or request not in names or len(set(names)) != len(names)
                or any(n.name.rpartition(".")[2] != canonical.name.rpartition(".")[2]
                       for n in names)):
            raise ValueError("Inconsistent observed identity")
        if request not in known:
            issues.append("observation-outside-inventory")
        if request in requested:
            issues.append("duplicate-request-observation")
        requested.add(request)
        if not isinstance(obs.edges, tuple) or not isinstance(obs.missing, tuple):
            raise ValueError("Invalid relation properties")
        if any(k not in RELATIONS for k in obs.missing) or len(set(obs.missing)) != len(obs.missing):
            raise ValueError("Invalid missing properties")
        total_edges += len(obs.edges)
        if total_edges > MAX_EDGES:
            raise ValueError("Graph edge limit exceeded")
        edges = set()
        for rel in obs.edges:
            if (not isinstance(rel, Relation) or rel.scope is not obs.scope
                    or rel.source != obs.canonical or rel.kind not in RELATIONS
                    or rel.kind in obs.missing):
                raise ValueError("Invalid observed edge")
            edge = Edge(canonical, rel.kind, Node(rel.scope, rel.target))
            if edge in edges:
                raise ValueError("Duplicate observed edge")
            edges.add(edge)
        if obs.missing:
            issues.append("relation-properties-missing")
        signature = (frozenset(names), frozenset(edges), frozenset(obs.missing))
        if canonical in by_canonical and by_canonical[canonical] != signature:
            issues.append("conflicting-canonical-observations")
        by_canonical[canonical] = signature
        for name in names:
            claims.setdefault(name, set()).add(canonical)
            if len(claims) > MAX_NODES:
                raise ValueError("Graph identity limit exceeded")
        valid.extend(edges)
    # Do not choose one owner for a disputed alias, including a canonical
    # name claimed by another canonical. Do not transitively merge claims.
    disputed = {name for name, owners in claims.items() if len(owners) != 1}
    if disputed:
        issues.append("conflicting-alias-claims")
    mapping = {name: next(iter(owners)) for name, owners in claims.items()
               if len(owners) == 1 and not (owners & disputed)}
    def resolve(node):
        return mapping.get(node, node)
    all_names = known | set(claims)
    if len(all_names) > MAX_NODES:
        raise ValueError("Graph node limit exceeded")
    nodes = {resolve(n) for n in all_names}
    observed = {resolve(n) for n in by_canonical}
    edges = set()
    for edge in valid:
        if edge.target not in all_names:
            issues.append("edge-target-outside-inventory-and-aliases")
        target = resolve(edge.target)
        source = resolve(edge.source)
        nodes.update((source, target))
        if len(nodes) > MAX_NODES:
            raise ValueError("Graph node limit exceeded")
        edges.add(Edge(source, edge.kind, target))
    if nodes - observed:
        issues.append("unobserved-graph-nodes")
    return Graph(tuple(sorted(nodes)), tuple(sorted(mapping.items())),
                 tuple(sorted(edges)), tuple(sorted(observed)),
                 tuple(dict.fromkeys(issues)))
