"""Pure resource models and fail-closed operation planning.

No subprocess, filesystem access, authentication or actual execution.
"""
from dataclasses import dataclass
from enum import Enum
import re
from typing import Protocol


class Scope(str, Enum):
    USER = "user"
    SYSTEM = "system"


class Runtime(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    FAILED = "failed"
    TRANSITIONING = "transitioning"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


class Startup(str, Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    STATIC = "static"
    MASKED = "masked"
    INDIRECT = "indirect"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


class Action(str, Enum):
    START = "start"
    STOP = "stop"
    RESTART = "restart"
    ENABLE = "enable"
    DISABLE = "disable"


@dataclass(frozen=True)
class Resource:
    adapter: str
    scope: Scope
    identifier: str

    def __post_init__(self):
        if not isinstance(self.scope, Scope):
            raise ValueError("Invalid scope")
        for value in (self.adapter, self.identifier):
            if not isinstance(value, str) or not re.fullmatch(
                r"[A-Za-z0-9_][A-Za-z0-9_.@:-]{0,254}", value
            ) or ".." in value:
                raise ValueError("Invalid resource identifier")


@dataclass(frozen=True)
class Observation:
    resource: Resource
    runtime: Runtime
    startup: Startup
    supported: frozenset[Action]

    def __post_init__(self):
        if not isinstance(self.resource, Resource):
            raise ValueError("Invalid resource")
        if not isinstance(self.runtime, Runtime) or not isinstance(self.startup, Startup):
            raise ValueError("Invalid observation")
        if not isinstance(self.supported, frozenset) or any(
            not isinstance(action, Action) for action in self.supported
        ):
            raise ValueError("Invalid capabilities")


@dataclass(frozen=True)
class Policy:
    """Explicit local authorization; default denies all mutations."""
    allowed: frozenset[Action] = frozenset()
    protected: bool = True

    def __post_init__(self):
        if type(self.protected) is not bool or not isinstance(self.allowed, frozenset):
            raise ValueError("Invalid policy")
        if any(not isinstance(action, Action) for action in self.allowed):
            raise ValueError("Invalid allowed actions")


class Observer(Protocol):
    def observe(self, resource: Resource) -> Observation:
        """Read-only observation. Never mutate the resource."""
        ...


@dataclass(frozen=True)
class Plan:
    resource: Resource
    action: Action
    expected: Observation
    permitted: bool
    no_op: bool
    administrative: bool
    reason: str
    # A plan is descriptive, never an authorization token.


def plan_action(observation: Observation, action: Action, policy: Policy = Policy()) -> Plan:
    """Compute a proposed single-resource operation, without executing it."""
    if not isinstance(action, Action):
        raise ValueError("Invalid action")
    if not isinstance(observation, Observation) or not isinstance(policy, Policy):
        raise ValueError("Invalid planning input")
    resource = observation.resource

    def result(permitted, reason, no_op=False):
        return Plan(resource, action, observation, permitted, no_op,
                    resource.scope is Scope.SYSTEM, reason)

    if policy.protected or action not in policy.allowed:
        return result(False, "Resource not explicitly authorized for this action")
    if action not in observation.supported:
        return result(False, "Action unsupported")
    if observation.runtime in (Runtime.UNKNOWN, Runtime.UNAVAILABLE, Runtime.TRANSITIONING):
        return result(False, "Runtime state not stable or known")
    if observation.startup in (Startup.UNKNOWN, Startup.UNAVAILABLE, Startup.MASKED):
        return result(False, "Startup state unavailable, unknown or masked")
    if action in (Action.ENABLE, Action.DISABLE):
        if observation.startup not in (Startup.ENABLED, Startup.DISABLED):
            return result(False, "Startup policy cannot be changed directly")
        desired = Startup.ENABLED if action is Action.ENABLE else Startup.DISABLED
        if observation.startup is desired:
            return result(True, "Startup already matches", True)
    elif action is Action.START and observation.runtime is Runtime.ACTIVE:
        return result(True, "Already active", True)
    elif action is Action.STOP and observation.runtime is Runtime.INACTIVE:
        return result(True, "Already inactive", True)
    return result(True, "Proposed operation; revalidate before execution")


def dry_run(plan: Plan) -> str:
    """Describe a plan without execution or privilege escalation."""
    state = "denied" if not plan.permitted else "no-op" if plan.no_op else "proposed"
    privilege = "administrative" if plan.administrative else "user"
    return f"{state}: {plan.action.value} {plan.resource.identifier} ({privilege}): {plan.reason}"
