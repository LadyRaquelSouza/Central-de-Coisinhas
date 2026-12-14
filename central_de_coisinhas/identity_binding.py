"""Compare graph identity and explicit unit observation without granting trust."""
from dataclasses import dataclass
from .core import Action
from .relation_graph import Graph, Node, MAX_ALIASES
from .relation_impact import analyze
from .relations import UnitRelations


@dataclass(frozen=True)
class Binding:
    requested: Node
    canonical: Node
    names: tuple[Node, ...]
    consistent: bool
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(graph: Graph, requested: Node,
           observation: UnitRelations | None = None) -> Binding:
    baseline = analyze(graph, requested, Action.STOP)
    canonical = baseline.target
    expected = {canonical, *(name for name, owner in graph.aliases
                            if owner == canonical)}
    issues = list(baseline.issues)
    consistent = True
    if canonical not in graph.observed or requested not in expected:
        issues.append("binding-graph-identity-unobserved")
        consistent = False
    if any(issue in graph.issues for issue in
           ("conflicting-alias-claims", "conflicting-canonical-observations")):
        issues.append("binding-graph-identity-disputed")
        consistent = False
    if observation is None:
        issues.append("binding-observation-unavailable")
        consistent = False
    elif not isinstance(observation, UnitRelations):
        raise ValueError("Invalid identity observation")
    else:
        try:
            if (observation.scope is not requested.scope
                    or observation.requested != requested.name
                    or observation.load_state != "loaded"
                    or not isinstance(observation.aliases, tuple)
                    or not 1 <= len(observation.aliases) <= MAX_ALIASES):
                raise ValueError("Invalid observed identity")
            names = tuple(Node(observation.scope, name) for name in observation.aliases)
            actual = Node(observation.scope, observation.canonical)
            if (len(set(names)) != len(names) or set(names) != expected
                    or actual != canonical or requested not in names
                    or actual not in names
                    or any(n.name.rpartition(".")[2] != canonical.name.rpartition(".")[2]
                           or n.name.rpartition(".")[0].endswith("@") for n in names)):
                raise ValueError("Identity drift")
        except ValueError:
            issues.append("binding-observation-inconsistent")
            consistent = False
    issues.extend(("binding-source-untrusted", "binding-freshness-unverified",
                   "binding-not-mutation-authorization"))
    return Binding(requested, canonical, tuple(sorted(expected)), consistent,
                   tuple(dict.fromkeys(issues)))
