"""Explicit inspection command and shared read-only entry point."""
from .core import Scope, Action
from .relation_graph import Node, consolidate
from .inventory import discover_units
from .relations import collect_relations, relation_arguments
from .source_coverage import Selection
from .dbus_context import Scope as BusScope
from .local_inspection import inspect, BUDGET_NS
from .boot_clock import sample, interval_issues
from .state_collector import arguments
from .criticality import classify_systemd
from .core import Resource
from .registry import Registration, Registry, read_registry, registry_path
import os
from pathlib import Path
from dataclasses import replace


def query(target, action, selection, *, discover=discover_units,
          relations=collect_relations, inspector=inspect, boot_reader=sample):
    """Validate before I/O; never expand the explicitly selected relation batch."""
    if not isinstance(target, Node) or not isinstance(action, Action) or not isinstance(selection, Selection):
        raise ValueError("Invalid inspection request")
    selected = tuple(dict.fromkeys((target, *selection.units)))
    if len(selected) > 32:
        raise ValueError("Relation selection exceeds limit")
    for node in selected:
        relation_arguments(node.scope, node.name)
        arguments(node)
    started = boot_reader()
    previous = started

    def check_window():
        nonlocal previous
        current = boot_reader()
        issues = (*interval_issues(started, current, BUDGET_NS),
                  *interval_issues(previous, current, BUDGET_NS))
        if issues:
            raise ValueError("Inspection query: " + "; ".join(issues))
        previous = current
        return current

    check_window()
    inventory = discover()
    check_window()
    report = relations(inventory, tuple((n.scope, n.name) for n in selected))
    check_window()
    graph = consolidate(inventory, report)
    identity = next((o for o in report.observations
                     if o.scope is target.scope and o.requested == target.name), None)
    check_window()
    result = inspector(graph, target, action, selection, identity_observation=identity)
    finished = check_window()
    result = replace(result, query_boot_start=started, query_boot_finish=finished)
    # Surface positive fundamental restrictions in both interfaces, without
    # claiming that a descriptive inspection is an operational plan.
    resource = Resource("systemd", target.scope, target.name)
    try:
        Registration(resource)
    except ValueError:
        return replace(result, issues=tuple(dict.fromkeys(
            (*result.issues, "inspection-target-not-supported-for-operation"))))
    classification = classify_systemd(resource, identity)
    return replace(result, issues=tuple(dict.fromkeys(
        (*result.issues, *classification.reasons, "executor-not-available"))))


def policy_summary(result, registry):
    """Describe saved intent, never grant permission or infer alias authority."""
    if not isinstance(registry, Registry):
        raise ValueError("Invalid registry")
    binding = result.binding
    action = result.impact.impact.action
    if binding is None:
        return {"status": "identity-unavailable", "locally_allowed": False}
    requested = Resource("systemd", binding.requested.scope, binding.requested.name)
    entry = next((e for e in registry.entries if e.resource == requested), None)
    aliases = {(n.scope, n.name) for n in binding.names}
    protected_alias = any(e.resource.adapter == "systemd" and e.resource != requested
                          and (e.resource.scope, e.resource.identifier) in aliases
                          and e.policy.protected for e in registry.entries)
    if entry is None:
        status = "not-registered"
    elif entry.policy.protected:
        status = "protected"
    elif protected_alias:
        status = "alias-protected"
    elif action not in entry.policy.allowed:
        status = "action-not-allowed"
    elif not binding.consistent:
        status = "identity-inconsistent"
    else:
        status = "local-intent-only"
    return {"status": status, "locally_allowed": status == "local-intent-only"}


def summary(result, registry=None):
    """Local summary, excluding addresses, socket cookies and process identities."""
    binding = result.binding
    def node(n):
        return {"scope": n.scope.value, "name": n.name}
    output = {
        "safe_for_mutation": False,
        "target": node(result.impact.impact.target),
        "requested": node(binding.requested) if binding else None,
        "action": result.impact.impact.action.value,
        "identity_consistent": binding.consistent if binding else False,
        "coverage": [{"source": e.source.value, "status": e.status.value,
                      "selected": e.selected, "explicit_failures": e.explicit_failures,
                      "positive_records": e.positive_records}
                     for e in result.context.coverage.entries] if result.context.coverage else [],
        "units": [{"node": node(r.node), "graph_affected": r.graph_affected,
                   "tcp_association": r.tcp_association, "unix_association": r.unix_association}
                  for r in result.impact.contextual_units],
        "issues": list(result.issues),
        "limitations": ["partial observations", "no authorization", "local output only"],
        "operation_status": "blocked",
    }
    if registry is not None:
        output["local_policy"] = policy_summary(result, registry)
    return output


def add_command(commands):
    command = commands.add_parser("inspect", help="Explicit read-only potential impact inspection")
    command.add_argument("identifier")
    command.add_argument("--scope", choices=("user", "system"), default="user")
    command.add_argument("--action", choices=tuple(a.value for a in Action), required=True)
    command.add_argument("--pid", type=int, action="append", default=[])
    command.add_argument("--unit", action="append", default=[],
                         metavar="SCOPE:UNIT")
    command.add_argument("--bus-scope", choices=("system", "session"))
    command.add_argument("--bus-name", action="append", default=[])


def handle_inspection(args, emit, *, reader=query, registry_reader=None):
    target = Node(Scope(args.scope), args.identifier)
    units = []
    for raw in args.unit:
        scope, separator, name = raw.partition(":")
        if not separator:
            raise ValueError("Explicit unit scope required")
        units.append(Node(Scope(scope), name))
    selection = Selection(tuple(args.pid), tuple(units),
                          BusScope(args.bus_scope) if args.bus_scope else None,
                          tuple(args.bus_name))
    result = reader(target, Action(args.action), selection)
    registry = (registry_reader() if registry_reader is not None else
                read_registry(registry_path(os.environ, Path.home())))
    emit(summary(result, registry))
    # Success means a descriptive report was produced, not that operation is safe.
    return 0
