"""Target-specific descriptive context; never infer consumer direction."""
from dataclasses import dataclass
from .communication_context import Context
from .relation_graph import Node
from .consumer_evidence import Consumer
from .declared_consumers import DeclaredConsumers
from . import tcp_peers, unix_diag_peers, dbus_units, cgroup_units
from .state_evidence import MAX_AGE_NS


@dataclass(frozen=True)
class SocketContext:
    pair: tcp_peers.PeerPair | unix_diag_peers.PeerPair
    left_units: tuple[Node, ...]
    right_units: tuple[Node, ...]


@dataclass(frozen=True)
class Projection:
    target: Node
    identities: tuple[Consumer, ...]
    memberships: tuple[cgroup_units.Match, ...] | None
    tcp: tuple[SocketContext, ...] | None
    unix: tuple[SocketContext, ...] | None
    dbus: tuple[dbus_units.Match, ...] | None
    declared: DeclaredConsumers | None
    context_reviewed_ns: int
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def project(context: Context, target: Node, now_ns: int) -> Projection:
    """Project by exact scoped node, retaining ambiguous socket endpoint units.

    Project only at the original review reference. Independently validate
    preserved source intervals; legacy matches without them cannot establish
    candidate attribution. No claim that membership still holds.
    """
    if (not isinstance(context, Context) or not isinstance(target, Node)
            or type(now_ns) is not int or now_ns < 0
            or type(context.reviewed_ns) is not int or context.reviewed_ns < 0
            or now_ns != context.reviewed_ns):
        raise ValueError("Projection requires original review reference")
    issues = list(context.issues)
    issues.extend(("target-context-coverage-incomplete",
                   "target-context-domain-unverified",
                   "target-context-simultaneity-unverified",
                   "target-context-direction-unverified",
                   "target-context-not-consumption-proof"))
    by_identity = {}
    memberships = None
    if context.cgroups is not None:
        if (not isinstance(context.cgroups, cgroup_units.Correlation)
                or len(context.cgroups.matches) > 32*32):
            raise ValueError("Invalid cgroup context")
        eligible = []
        for m in context.cgroups.matches:
            if (not isinstance(m, cgroup_units.Match)
                    or not isinstance(m.identity, Consumer)
                    or not isinstance(m.node, Node)):
                raise ValueError("Invalid membership match")
            if not cgroup_units.intervals_recent((m.membership_interval, m.unit_interval), now_ns):
                issues.append("target-context-membership-time-unverified")
                continue
            eligible.append(m)
            by_identity.setdefault(m.identity, set()).add(m.node)
        memberships = tuple(m for m in eligible if m.node == target)
    dbus = None
    if context.dbus is not None:
        if (not isinstance(context.dbus, dbus_units.Review)
                or len(context.dbus.matches) > 32*32):
            raise ValueError("Invalid D-Bus context")
        eligible = []
        for m in context.dbus.matches:
            if (not isinstance(m, dbus_units.Match) or not isinstance(m.identity, Consumer)
                    or not isinstance(m.node, Node)):
                raise ValueError("Invalid D-Bus match")
            if not cgroup_units.intervals_recent((m.dbus_interval, m.membership_interval,
                                                   m.unit_interval), now_ns):
                issues.append("target-context-dbus-time-unverified")
                continue
            eligible.append(m)
            by_identity.setdefault(m.identity, set()).add(m.node)
        dbus = tuple(m for m in eligible if m.node == target)
    identities = tuple(sorted((i for i, nodes in by_identity.items() if target in nodes),
                              key=lambda i: (i.pid, i.start_ticks)))
    if any(len(by_identity[i]) > 1 for i in identities):
        issues.append("target-context-attribution-ambiguous")

    def sockets(source, cls, pair_cls):
        if source is None:
            return None
        if not isinstance(source, cls) or len(source.pairs) > 4096:
            raise ValueError("Invalid socket context")
        result = []
        for pair in source.pairs:
            if not isinstance(pair, pair_cls):
                raise ValueError("Invalid peer pair")
            left = tuple(sorted(by_identity.get(pair.left.identity, ())))
            right = tuple(sorted(by_identity.get(pair.right.identity, ())))
            if target not in left and target not in right:
                continue
            if any(c.finished_ns > now_ns or now_ns-c.started_ns > MAX_AGE_NS
                   for c in (pair.left, pair.right)):
                issues.append("target-context-socket-time-unverified")
                continue
            if not left or not right:
                issues.append("target-context-peer-unit-unresolved")
            if len(left) > 1 or len(right) > 1:
                issues.append("target-context-attribution-ambiguous")
            result.append(SocketContext(pair, left, right))
        return tuple(result)

    tcp = sockets(context.tcp, tcp_peers.PeerReview, tcp_peers.PeerPair)
    unix = sockets(context.unix, unix_diag_peers.PeerReview, unix_diag_peers.PeerPair)
    declared = context.declared
    if declared is not None:
        if not isinstance(declared, DeclaredConsumers):
            raise ValueError("Invalid declared context")
        if declared.target != target:
            declared = None
            issues.append("target-context-declared-target-mismatch")
    if not identities and not declared:
        issues.append("target-context-no-attribution-not-proof-of-absence")
    return Projection(target, identities, memberships, tcp, unix, dbus,
                      declared, context.reviewed_ns, tuple(dict.fromkeys(issues)))
