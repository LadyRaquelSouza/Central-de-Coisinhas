"""Operational planning boundary; all mutations remain blocked at this stage.

Existing core/group/profile planners model hypothetical state transitions.
They are not an operational authorization interface.
"""
from .core import Action, Observation, Plan, Scope, Resource
from .groups import GroupPlan
from .profiles import Profile, ProfilePlan, Snapshot, restoration_profile
from .observed_protection import evaluate_observed


def plan_guarded_action(observation: Observation, action: Action, *,
                        identity_observation=None, composition=None) -> Plan:
    if not isinstance(observation, Observation) or not isinstance(action, Action):
        raise ValueError("Invalid planning input")
    resource = observation.resource
    veto = evaluate_observed(resource, action, identity_observation, composition)
    # Explicit independent barrier: never convert a non-veto to authorization.
    reasons = tuple(dict.fromkeys((*veto.reasons, "executor-not-available")))
    return Plan(resource, action, observation, False, False,
                resource.scope is Scope.SYSTEM, "; ".join(reasons))


def plan_guarded_group(targets, action, observations, *, composition=None,
                       identity_observations=None) -> GroupPlan:
    if not isinstance(action, Action) or not isinstance(targets, tuple) or not targets:
        raise ValueError("Invalid group input")
    if any(not isinstance(r, Resource) for r in targets) or len(set(targets)) != len(targets):
        raise ValueError("Invalid targets")
    observed = _index(observations)
    reasons = []
    for resource in targets:
        observation = observed.get(resource)
        if observation is None:
            reasons.append(resource.identifier + ": missing-current-observation")
            continue
        plan = plan_guarded_action(observation, action,
                                   identity_observation=(identity_observations or {}).get(resource),
                                   composition=composition)
        reasons.append(resource.identifier + ": " + plan.reason)
    reasons.append("executor-not-available")
    return GroupPlan(False, (), "; ".join(dict.fromkeys(reasons)))


def _index(observations):
    if not isinstance(observations, tuple) or any(not isinstance(o, Observation) for o in observations):
        raise ValueError("Invalid observations")
    result = {o.resource: o for o in observations}
    if len(result) != len(observations):
        raise ValueError("Duplicate observation")
    return result


def plan_guarded_profile(profile: Profile, observations: tuple[Observation, ...], *,
                         composition=None, identity_observations=None) -> ProfilePlan:
    if not isinstance(profile, Profile):
        raise ValueError("Invalid profile")
    observed = _index(observations)
    reasons = []
    from .core import Runtime, Startup
    for desired in profile.entries:
        obs = observed.get(desired.resource)
        if obs is None:
            reasons.append(desired.resource.identifier + ": missing-current-observation")
            continue
        for wanted, current, yes, no in (
            (desired.runtime, obs.runtime, Action.START, Action.STOP),
            (desired.startup, obs.startup, Action.ENABLE, Action.DISABLE),
        ):
            if wanted is None or wanted is current:
                continue
            action = yes if wanted in (Runtime.ACTIVE, Startup.ENABLED) else no
            result = plan_guarded_group((desired.resource,), action, observations,
                                        composition=composition,
                                        identity_observations=identity_observations)
            reasons.append(result.reason)
    reasons.append("executor-not-available")
    return ProfilePlan(False, (), "; ".join(dict.fromkeys(reasons)))


def plan_guarded_restoration(snapshot: Snapshot, observations: tuple[Observation, ...], **kwargs):
    if not isinstance(snapshot, Snapshot):
        raise ValueError("Invalid snapshot")
    return plan_guarded_profile(restoration_profile(snapshot), observations, **kwargs)
