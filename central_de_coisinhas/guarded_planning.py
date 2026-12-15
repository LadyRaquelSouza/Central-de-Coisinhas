"""Operational planning boundary; all mutations remain blocked at this stage.

Existing core/group/profile planners model hypothetical state transitions.
They are not an operational authorization interface.
"""
from .core import Action, Observation, Plan, Scope, Resource
from .groups import GroupPlan
from .profiles import Profile, ProfilePlan, Snapshot, restoration_profile
from .observed_protection import evaluate_observed
from .context_review import review_context
from .contract_layers import Composition
from .environment import Environment
from .communication_impact import Review as CommunicationReview
from .relation_graph import Node
from .local_inspection import Inspection, BUDGET_NS
from .state_evidence import MAX_AGE_NS
from time import monotonic_ns
from .boot_clock import sample as boot_sample, interval_issues
from .identity_binding import Binding
from .criticality import classify_systemd
from .action_criteria import review as review_criteria
from .registry import Registry, Registration
from .action_criticality import Claim
from datetime import datetime, timezone
from .trust_diagnostics import planning_reasons


def _context_reasons(environment, composition):
    if environment is not None and not isinstance(environment, Environment):
        raise ValueError("Invalid environment")
    if composition is not None and not isinstance(composition, Composition):
        raise ValueError("Invalid composition")
    if environment is None or composition is None:
        return ("context-review-unavailable",)
    # UTC wall clock, not a trusted time source. No caller date override.
    review = review_context(environment, composition, today=datetime.now(timezone.utc).date())
    return tuple("context-review:" + issue for issue in review.issues)



def _dynamic_reasons(resource, action, report):
    # Caller-supplied reports are descriptive, not authenticated credentials.
    if report is None:
        return ("dynamic-review-unavailable",)
    if not isinstance(report, CommunicationReview):
        raise ValueError("Invalid dynamic review")
    if (resource.adapter != "systemd"
            or report.impact.target != Node(resource.scope, resource.identifier)
            or report.impact.action is not action):
        return ("dynamic-review-target-or-action-mismatch",)
    reasons = ["dynamic-review-untrusted", "dynamic-review-coverage-incomplete"]
    if report.communication is None:
        reasons.append("dynamic-review-communication-unavailable")
    if report.impact.affected:
        reasons.append("dynamic-review-potential-graph-impact")
    if any(row.tcp_association or row.unix_association for row in report.contextual_units):
        reasons.append("dynamic-review-peer-associations")
    return tuple(reasons)


def _inspection_reasons(resource, action, inspection, identity_observation):
    if inspection is None:
        return ("inspection-review-unavailable",)
    if not isinstance(inspection, Inspection):
        raise ValueError("Invalid local inspection")
    reasons = ["inspection-review-untrusted", "inspection-review-freshness-unverified"]
    # Compare with local time only as a negative diagnostic, never proof of provenance.
    now = monotonic_ns()
    binding = inspection.binding
    if resource.adapter != "systemd" or not isinstance(binding, Binding):
        return tuple(reasons + ["inspection-review-identity-unavailable"])
    requested = Node(resource.scope, resource.identifier)
    report = inspection.impact
    if (binding.requested != requested or binding.canonical != report.impact.target
            or report.impact.action is not action):
        return tuple(reasons + ["inspection-review-target-or-action-mismatch"])
    classified = classify_systemd(resource, identity_observation)
    names = {Node(r.scope, r.identifier) for r in classified.identities}
    if (binding.consistent is not True or not classified.evidence.identity_verified
            or not isinstance(binding.names, tuple)
            or any(not isinstance(n, Node) for n in binding.names)
            or len(binding.names) != len(names)
            or names != set(binding.names) or binding.canonical not in names
            or identity_observation.canonical != binding.canonical.name):
        return tuple(reasons + ["inspection-review-identity-inconsistent"])
    if (type(inspection.started_ns) is not int or type(inspection.finished_ns) is not int
            or not 0 <= inspection.started_ns <= inspection.finished_ns
            or type(inspection.context.reviewed_ns) is not int
            or inspection.context.reviewed_ns != inspection.finished_ns
            or report.communication is None
            or report.communication.target != binding.canonical
            or type(report.communication.context_reviewed_ns) is not int
            or report.communication.context_reviewed_ns != inspection.finished_ns):
        return tuple(reasons + ["inspection-review-reference-inconsistent"])
    if inspection.finished_ns - inspection.started_ns >= BUDGET_NS:
        reasons.append("inspection-review-budget-exhausted")
    if type(now) is not int or now < 0:
        reasons.append("inspection-review-clock-invalid")
    elif inspection.finished_ns > now:
        reasons.append("inspection-review-future")
    elif now - inspection.started_ns >= MAX_AGE_NS:
        reasons.append("inspection-review-stale")
    # Check both the collected interval and its age at decision time.
    current_boot = boot_sample()
    for issue in (*interval_issues(inspection.boot_start, inspection.boot_finish, BUDGET_NS),
                  *interval_issues(inspection.boot_finish, current_boot, MAX_AGE_NS),
                  *interval_issues(inspection.boot_start, current_boot, MAX_AGE_NS)):
        reasons.append("inspection-review-" + issue)
    outer_start, outer_finish = inspection.query_boot_start, inspection.query_boot_finish
    for issue in (*interval_issues(outer_start, outer_finish, BUDGET_NS),
                  *interval_issues(outer_start, current_boot, MAX_AGE_NS),
                  *interval_issues(outer_finish, current_boot, MAX_AGE_NS)):
        reasons.append("inspection-review-query-" + issue)
    if outer_start is not None and outer_finish is not None:
        for issue in (*interval_issues(outer_start, inspection.boot_start, BUDGET_NS),
                      *interval_issues(inspection.boot_finish, outer_finish, BUDGET_NS)):
            reasons.append("inspection-review-query-" + issue)
    # Positive impact is retained as a precaution even if evidence is stale.
    reasons.append("inspection-review-coverage-incomplete")
    if report.impact.affected:
        reasons.append("inspection-review-potential-graph-impact")
    if any(row.tcp_association or row.unix_association for row in report.contextual_units):
        reasons.append("inspection-review-peer-associations")
    return tuple(reasons)


def _criteria_reasons(observation, action, registry, claims, identity, composition):
    if registry is not None and not isinstance(registry, Registry):
        raise ValueError("Invalid registry")
    if (not isinstance(claims, tuple) or len(claims) > 4096
            or any(not isinstance(c, Claim) for c in claims)
            or len({(c.resource, c.action) for c in claims}) != len(claims)):
        raise ValueError("Invalid claims")
    # Preserve the previous blocked-plan behavior for unsupported resources.
    try:
        Registration(observation.resource)
    except ValueError:
        return ("criteria:unsupported-resource",)
    result = review_criteria(observation, action, registry,
                             identity_observation=identity,
                             composition=composition, claims=claims)
    return result.reasons


def plan_guarded_action(observation: Observation, action: Action, *,
                        identity_observation=None, composition=None, environment=None,
                        dynamic_review=None, inspection=None, registry=None, claims=(), trust_diagnostic=None) -> Plan:
    if not isinstance(observation, Observation) or not isinstance(action, Action):
        raise ValueError("Invalid planning input")
    resource = observation.resource
    veto = evaluate_observed(resource, action, identity_observation, composition)
    # Explicit independent barrier: never convert a non-veto to authorization.
    reasons = tuple(dict.fromkeys((*veto.reasons, *_context_reasons(environment, composition), *planning_reasons(trust_diagnostic, composition), *_dynamic_reasons(resource, action, dynamic_review), *_inspection_reasons(resource, action, inspection, identity_observation), *_criteria_reasons(observation, action, registry, claims, identity_observation, composition), "executor-not-available")))
    return Plan(resource, action, observation, False, False,
                resource.scope is Scope.SYSTEM, "; ".join(reasons))


def plan_guarded_group(targets, action, observations, *, composition=None,
                       identity_observations=None, environment=None, dynamic_reviews=None, inspections=None,
                       registry=None, claims=(), trust_diagnostic=None) -> GroupPlan:
    if not isinstance(action, Action) or not isinstance(targets, tuple) or not targets:
        raise ValueError("Invalid group input")
    if any(not isinstance(r, Resource) for r in targets) or len(set(targets)) != len(targets):
        raise ValueError("Invalid targets")
    observed = _index(observations)
    reasons = list((*_context_reasons(environment, composition), *planning_reasons(trust_diagnostic, composition)))
    for resource in targets:
        observation = observed.get(resource)
        if observation is None:
            reasons.append(resource.identifier + ": missing-current-observation")
            continue
        plan = plan_guarded_action(observation, action,
                                   identity_observation=(identity_observations or {}).get(resource),
                                   composition=composition, environment=environment,
                                   dynamic_review=(dynamic_reviews or {}).get((resource, action)),
                                   inspection=(inspections or {}).get((resource, action)),
                                   registry=registry, claims=claims, trust_diagnostic=trust_diagnostic)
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
                         composition=None, identity_observations=None, environment=None,
                         dynamic_reviews=None, inspections=None,
                         registry=None, claims=(), trust_diagnostic=None) -> ProfilePlan:
    if not isinstance(profile, Profile):
        raise ValueError("Invalid profile")
    observed = _index(observations)
    reasons = list((*_context_reasons(environment, composition), *planning_reasons(trust_diagnostic, composition)))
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
                                        identity_observations=identity_observations, environment=environment,
                                        dynamic_reviews=dynamic_reviews, inspections=inspections,
                                        registry=registry, claims=claims, trust_diagnostic=trust_diagnostic)
            reasons.append(result.reason)
    reasons.append("executor-not-available")
    return ProfilePlan(False, (), "; ".join(dict.fromkeys(reasons)))


def plan_guarded_restoration(snapshot: Snapshot, observations: tuple[Observation, ...], **kwargs):
    if not isinstance(snapshot, Snapshot):
        raise ValueError("Invalid snapshot")
    return plan_guarded_profile(restoration_profile(snapshot), observations, **kwargs)
