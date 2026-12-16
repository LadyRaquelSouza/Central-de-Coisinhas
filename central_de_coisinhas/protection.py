"""Pure mandatory veto model. A non-veto is never authorization."""
from dataclasses import dataclass
from enum import Enum
from .core import Action, Resource, Scope
from .registry import Registration
from .contracts import Protection
from .xdg import valid_id


class Criticality(str, Enum):
    UNKNOWN = "unknown"
    ESSENTIAL = "essential"
    NONESSENTIAL = "nonessential"


@dataclass(frozen=True)
class Evidence:
    resource: Resource
    criticality: Criticality = Criticality.UNKNOWN
    identity_verified: bool = False

    def __post_init__(self):
        if not isinstance(self.resource, Resource) or not isinstance(self.criticality, Criticality):
            raise ValueError("Invalid evidence")
        if type(self.identity_verified) is not bool:
            raise ValueError("Invalid identity evidence")


@dataclass(frozen=True)
class Veto:
    reasons: tuple[str, ...]

    @property
    def blocked(self):
        return bool(self.reasons)

    @property
    def safe_for_mutation(self):
        return False


# Exact preventive baseline; not a complete essential-unit list.
FUNDAMENTAL = (
    Protection(Resource("systemd", Scope.SYSTEM, "dbus.service"), "system-bus"),
    Protection(Resource("systemd", Scope.SYSTEM, "dbus.socket"), "system-bus"),
    Protection(Resource("systemd", Scope.USER, "dbus.service"), "session-bus"),
    Protection(Resource("systemd", Scope.USER, "dbus-broker.service"), "session-bus"),
    Protection(Resource("systemd", Scope.SYSTEM, "dbus-broker.service"), "system-bus"),
    Protection(Resource("systemd", Scope.USER, "dbus.socket"), "session-bus"),
    Protection(Resource("systemd", Scope.SYSTEM, "systemd-logind.service"), "session-management"),
    Protection(Resource("systemd", Scope.SYSTEM, "systemd-udevd.service"), "device-management"),
    Protection(Resource("systemd", Scope.SYSTEM, "systemd-journald.service"), "system-journal"),
    Protection(Resource("systemd", Scope.SYSTEM, "polkit.service"), "authorization"),
    Protection(Resource("systemd", Scope.SYSTEM, "display-manager.service"), "graphical-login"),
    Protection(Resource("systemd", Scope.SYSTEM, "systemd-remount-fs.service"), "boot-filesystems"),
    Protection(Resource("systemd", Scope.SYSTEM, "systemd-fsck-root.service"), "boot-filesystems"),
    Protection(Resource("systemd", Scope.SYSTEM, "systemd-udevd-control.socket"), "device-management"),
    Protection(Resource("systemd", Scope.SYSTEM, "systemd-udevd-kernel.socket"), "device-management"),
)


def evaluate(resource: Resource, action: Action, evidence: Evidence | None = None,
             restrictions: tuple[Protection, ...] = ()) -> Veto:
    """Evaluate an exact identity without consulting any local permission.

    Evidence is a placeholder for a future trusted observation/classifier,
    not an assertion that callers may use to authorize operations.
    Restrictions are additional deny-only hints, never a replacement baseline.
    """
    if not isinstance(resource, Resource) or not isinstance(action, Action):
        raise ValueError("Invalid veto input")
    if evidence is not None and not isinstance(evidence, Evidence):
        raise ValueError("Invalid evidence")
    if not isinstance(restrictions, tuple) or len(restrictions) > 16384:
        raise ValueError("Invalid restrictions")
    for rule in restrictions:
        if (not isinstance(rule, Protection) or not isinstance(rule.resource, Resource)
                or not isinstance(rule.reason, str) or not rule.reason.strip()
                or len(rule.reason) > 256 or not rule.reason.isprintable()):
            raise ValueError("Invalid restriction")
        Registration(rule.resource)
        if rule.resource.adapter == "xdg" and not valid_id(rule.resource.identifier):
            raise ValueError("Invalid restriction identity")
    reasons = []
    try:
        Registration(resource)
        if resource.adapter == "xdg":
            if not valid_id(resource.identifier) or action not in (Action.ENABLE, Action.DISABLE):
                reasons.append("unsupported-resource-action")
    except ValueError:
        reasons.append("unsupported-resource-action")
    for rule in FUNDAMENTAL:
        if rule.resource == resource:
            reasons.append("fundamental:" + rule.reason)
    for rule in restrictions:
        if rule.resource == resource:
            reasons.append("contract:" + rule.reason)
    if evidence is None or evidence.resource != resource or not evidence.identity_verified:
        reasons.append("identity-unverified")
    if evidence is None or evidence.resource != resource or evidence.criticality is Criticality.UNKNOWN:
        reasons.append("criticality-unknown")
    elif evidence.criticality is Criticality.ESSENTIAL:
        reasons.append("essential-resource")
    return Veto(tuple(dict.fromkeys(reasons)))
