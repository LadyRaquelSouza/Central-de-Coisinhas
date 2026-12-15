"""Explicit local policy editing; configuration only, never service execution."""
from .core import Policy, Resource
from .registry import Registry, Registration, update_registry
from .protection import FUNDAMENTAL
from .xdg import valid_id


def revise(registry: Registry, resource: Resource, policy: Policy) -> Registry:
    """Replace exactly one registered policy; no alias permission propagation."""
    if not isinstance(registry, Registry):
        raise ValueError("Invalid registry")
    entry = Registration(resource, policy)
    if resource.adapter == "xdg" and not valid_id(resource.identifier):
        raise ValueError("Invalid XDG identity")
    if policy.protected and policy.allowed:
        raise ValueError("Protected policy must have no allowed actions")
    if not policy.protected and not policy.allowed:
        raise ValueError("Specify at least one action or keep protection")
    if not policy.protected and any(rule.resource == resource for rule in FUNDAMENTAL):
        raise ValueError("Fundamental resource cannot be unprotected")
    if not any(e.resource == resource for e in registry.entries):
        raise ValueError("Resource not registered")
    return Registry(tuple(entry if e.resource == resource else e for e in registry.entries))


def save(path, resource: Resource, policy: Policy, *, expected=None) -> Registry:
    """Compare the GUI draft and update under the same writer lock."""
    def transform(current):
        if expected is not None and current.policy_for(resource) != expected:
            raise ValueError("Policy changed; reload")
        return revise(current, resource, policy)
    return update_registry(path, transform)
