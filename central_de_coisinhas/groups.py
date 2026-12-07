"""Pure, conservative group planning over an explicit dependency snapshot."""
from dataclasses import dataclass
from .core import Action, Observation, Plan, Resource, Runtime, plan_action
from .registry import Registry


@dataclass(frozen=True)
class Dependency:
    dependent: Resource
    required: Resource
    origin: str = "local"

    def __post_init__(self):
        if not isinstance(self.dependent, Resource) or not isinstance(self.required, Resource):
            raise ValueError("Invalid dependency")
        if self.origin not in ("local", "system"):
            raise ValueError("Invalid dependency origin")


@dataclass(frozen=True)
class GroupPlan:
    permitted: bool
    steps: tuple[Plan, ...]
    reason: str


def resource_key(resource):
    return resource.adapter, resource.scope.value, resource.identifier


def plan_group(targets: tuple[Resource, ...], action: Action,
               observations: tuple[Observation, ...], dependencies: tuple[Dependency, ...],
               registry: Registry, *, complete: bool = False) -> GroupPlan:
    """Plan only explicitly selected resources, never implicitly mutate others.

    Completeness is a caller assertion about both forward and reverse edges.
    Future collectors and executor must establish it, not infer from registration.
    """
    def denied(reason):
        return GroupPlan(False, (), reason)

    if not isinstance(action, Action) or not isinstance(registry, Registry):
        raise ValueError("Invalid planning input")
    if not targets or any(not isinstance(r, Resource) for r in targets):
        raise ValueError("Invalid targets")
    if len(set(targets)) != len(targets):
        raise ValueError("Duplicate target")
    if any(not isinstance(o, Observation) for o in observations):
        raise ValueError("Invalid observation")
    observed = {o.resource: o for o in observations}
    if len(observed) != len(observations):
        raise ValueError("Duplicate observation")
    if any(not isinstance(d, Dependency) for d in dependencies):
        raise ValueError("Invalid dependency")
    if type(complete) is not bool:
        raise ValueError("Invalid completeness")
    if not complete:
        return denied("Dependency snapshot incomplete")
    if action is Action.RESTART:
        return denied("Grouped restart requires impact and recovery planning")

    selected = set(targets)
    forward = {}
    reverse = {}
    for edge in dependencies:
        forward.setdefault(edge.dependent, set()).add(edge.required)
        reverse.setdefault(edge.required, set()).add(edge.dependent)

    # Inspect the connected component, including unregistered resources.
    relevant = set(selected)
    pending = list(selected)
    while pending:
        node = pending.pop()
        for neighbor in forward.get(node, set()) | reverse.get(node, set()):
            if neighbor not in relevant:
                relevant.add(neighbor)
                pending.append(neighbor)
    if any(node not in observed for node in relevant):
        return denied("Missing dependency observation")

    # Iterative topological ordering avoids recursive traversal limits.
    remaining = {node: len(forward.get(node, set())) for node in relevant}
    ready = sorted((n for n in relevant if remaining[n] == 0), key=resource_key)
    ordered = []
    while ready:
        node = ready.pop(0)
        ordered.append(node)
        for dependent in reverse.get(node, set()):
            remaining[dependent] -= 1
            if remaining[dependent] == 0:
                ready.append(dependent)
        ready.sort(key=resource_key)
    if len(ordered) != len(relevant):
        return denied("Dependency cycle")

    steps = {}
    for resource in sorted(selected, key=resource_key):
        plan = plan_action(observed[resource], action, registry.policy_for(resource))
        if not plan.permitted:
            return denied("Individual action denied: " + resource.identifier + ": " + plan.reason)
        steps[resource] = plan

    if action is Action.START:
        for resource in selected:
            if steps[resource].no_op:
                continue
            for required in forward.get(resource, set()):
                if required not in selected and observed[required].runtime is not Runtime.ACTIVE:
                    return denied("Required resource not active or selected")
    elif action is Action.STOP:
        for resource in selected:
            if steps[resource].no_op:
                continue
            # Even an inactive intermediate unit may have active dependents.
            seen = set()
            pending = list(reverse.get(resource, set()))
            while pending:
                dependent = pending.pop()
                if dependent in seen:
                    continue
                seen.add(dependent)
                if dependent not in selected and observed[dependent].runtime is not Runtime.INACTIVE:
                    return denied("Shared or uncertain dependent must be preserved")
                pending.extend(reverse.get(dependent, set()))
    elif action in (Action.ENABLE, Action.DISABLE):
        # Startup relations and runtime dependencies are not equivalent.
        if any(forward.get(n) or reverse.get(n) for n in selected):
            return denied("Startup dependency effects require separate analysis")

    if action is Action.STOP:
        ordered.reverse()
    return GroupPlan(True, tuple(steps[n] for n in ordered if n in selected),
                     "Descriptive group plan; revalidation required")
