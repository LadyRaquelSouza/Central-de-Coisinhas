"""Pure D-Bus name context; registration never proves communication."""
from dataclasses import dataclass
from enum import Enum
import re
from .state_evidence import MAX_AGE_NS

MAX_NAMES = 4096
MAX_SELECTION = 32
DRIVER = "org.freedesktop.DBus"


class Scope(str, Enum):
    SYSTEM = "system"
    SESSION = "session"


def valid_name(name, unique=False):
    if not isinstance(name, str) or not 1 <= len(name) <= 255:
        return False
    pattern = r":[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+" if unique else (
        r"[A-Za-z_-][A-Za-z0-9_-]*(?:\.[A-Za-z_-][A-Za-z0-9_-]*)+")
    return re.fullmatch(pattern, name, re.ASCII) is not None


def valid_bus_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-fA-F]{32}", value) is not None


@dataclass(frozen=True)
class Snapshot:
    scope: Scope
    bus_id: str
    owned: tuple[str, ...]
    activatable: tuple[str, ...]
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class NameContext:
    name: str
    listed_owned: bool
    listed_activatable: bool


@dataclass(frozen=True)
class Review:
    scope: Scope
    bus_id: str
    names: tuple[NameContext, ...]
    recent: bool
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def _names(values, allow_unique):
    if not isinstance(values, tuple) or len(values) > MAX_NAMES:
        raise ValueError("Invalid name list")
    for name in values:
        if not (valid_name(name) or (allow_unique and valid_name(name, True))):
            raise ValueError("Invalid bus name")
    if len(set(values)) != len(values):
        raise ValueError("Duplicate bus name")
    return set(values)


def review(snapshot: Snapshot, selected: tuple[str, ...], now_ns: int) -> Review:
    """Compare explicitly selected names against two descriptive lists."""
    if (not isinstance(snapshot, Snapshot) or not isinstance(snapshot.scope, Scope)
            or not valid_bus_id(snapshot.bus_id)
            or type(snapshot.started_ns) is not int
            or type(snapshot.finished_ns) is not int
            or type(now_ns) is not int
            or not 0 <= snapshot.started_ns <= snapshot.finished_ns
            or now_ns < 0):
        raise ValueError("Invalid snapshot")
    if (not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION
            or any(not valid_name(n) or n == DRIVER for n in selected)
            or len(set(selected)) != len(selected)):
        raise ValueError("Invalid selected names")
    owned = _names(snapshot.owned, True)
    activatable = _names(snapshot.activatable, False)
    recent = (snapshot.finished_ns <= now_ns
              and now_ns-snapshot.started_ns <= MAX_AGE_NS)
    issues = ["dbus-context-coverage-incomplete", "dbus-context-not-atomic",
              "dbus-context-bus-provenance-unverified",
              "dbus-context-owner-unverified", "dbus-context-not-consumption-proof"]
    if not recent:
        issues.append("dbus-context-time-unverified")
    names = tuple(NameContext(n, n in owned, n in activatable) for n in selected)
    if any(not n.listed_owned and not n.listed_activatable for n in names):
        issues.append("dbus-context-unlisted-not-proof-of-absence")
    return Review(snapshot.scope, snapshot.bus_id, names, recent, tuple(issues))
