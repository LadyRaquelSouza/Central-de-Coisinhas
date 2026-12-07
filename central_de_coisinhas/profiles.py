"""Immutable desired states and observed snapshots; no mutation executor."""
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import re
from .core import Action, Observation, Resource, Runtime, Scope, Startup
from .groups import Dependency, GroupPlan, plan_group
from .registry import Registration, Registry, unique_object, MAX_BYTES


@dataclass(frozen=True)
class Desired:
    resource: Resource
    runtime: Runtime | None = None
    startup: Startup | None = None

    def __post_init__(self):
        Registration(self.resource)
        if self.runtime is not None and (not isinstance(self.runtime, Runtime) or self.runtime not in (Runtime.ACTIVE, Runtime.INACTIVE)):
            raise ValueError("Unsupported desired runtime")
        if self.startup is not None and (not isinstance(self.startup, Startup) or self.startup not in (Startup.ENABLED, Startup.DISABLED)):
            raise ValueError("Unsupported desired startup")
        if self.runtime is None and self.startup is None:
            raise ValueError("Empty desired state")
        if self.resource.adapter == "xdg" and self.runtime is not None:
            raise ValueError("XDG runtime not supported")


def validate_name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,63}", name):
        raise ValueError("Invalid profile or snapshot name")


@dataclass(frozen=True)
class Profile:
    name: str
    entries: tuple[Desired, ...]

    def __post_init__(self):
        validate_name(self.name)
        if not isinstance(self.entries, tuple) or any(not isinstance(x, Desired) for x in self.entries):
            raise ValueError("Invalid profile entries")
        if len({x.resource for x in self.entries}) != len(self.entries):
            raise ValueError("Duplicate desired resource")


@dataclass(frozen=True)
class Snapshot:
    name: str
    captured_at: datetime
    observations: tuple[Observation, ...]

    def __post_init__(self):
        validate_name(self.name)
        if not isinstance(self.captured_at, datetime) or self.captured_at.utcoffset() is None:
            raise ValueError("Timestamp must be timezone-aware")
        if not isinstance(self.observations, tuple) or any(not isinstance(x, Observation) for x in self.observations):
            raise ValueError("Invalid snapshot observations")
        if len({x.resource for x in self.observations}) != len(self.observations):
            raise ValueError("Duplicate observation")


def capture(name, observations, *, now=None):
    return Snapshot(name, datetime.now(timezone.utc) if now is None else now, observations)


def restoration_profile(snapshot: Snapshot) -> Profile:
    """Refuse ambiguous restoration rather than silently omit captured states."""
    entries = []
    for obs in snapshot.observations:
        runtime = obs.runtime if obs.resource.adapter != "xdg" else None
        entries.append(Desired(obs.resource, runtime, obs.startup))
    return Profile(snapshot.name, tuple(entries))


@dataclass(frozen=True)
class ProfilePlan:
    permitted: bool
    groups: tuple[GroupPlan, ...]
    reason: str


def plan_profile(profile: Profile, observations: tuple[Observation, ...],
                 dependencies: tuple[Dependency, ...], registry: Registry,
                 *, complete: bool = False) -> ProfilePlan:
    """Plan independent desired state changes against current observations.

    Mixed mutations are deliberately blocked until cross-phase simulation and
    indirect effects can be validated. No implicit changes are permitted.
    """
    def deny(reason):
        return ProfilePlan(False, (), reason)
    if type(complete) is not bool:
        raise ValueError("Invalid completeness")
    if not complete:
        return deny("Dependency snapshot incomplete")
    if not isinstance(profile, Profile) or not isinstance(registry, Registry):
        raise ValueError("Invalid planning input")
    observed = {o.resource: o for o in observations}
    if len(observed) != len(observations):
        raise ValueError("Duplicate observation")
    registered = {x.resource for x in registry.entries}
    changes = {}
    for desired in profile.entries:
        if desired.resource not in registered:
            return deny("Resource not registered")
        obs = observed.get(desired.resource)
        if obs is None:
            return deny("Missing current observation")
        for wanted, current, yes, no in (
            (desired.runtime, obs.runtime, Action.START, Action.STOP),
            (desired.startup, obs.startup, Action.ENABLE, Action.DISABLE),
        ):
            if wanted is None or wanted is current:
                continue
            if desired.resource.adapter == "xdg":
                return deny("XDG planning integration pending")
            action = yes if wanted in (Runtime.ACTIVE, Startup.ENABLED) else no
            changes.setdefault(action, []).append(desired.resource)
    if len(changes) > 1:
        return deny("Mixed action phases require impact simulation")
    groups = []
    for action, targets in changes.items():
        group = plan_group(tuple(targets), action, observations, dependencies, registry, complete=complete)
        if not group.permitted:
            return deny(group.reason)
        groups.append(group)
    return ProfilePlan(True, tuple(groups), "Descriptive plan; revalidation required")


def identity(resource):
    return {"adapter": resource.adapter, "scope": resource.scope.value, "identifier": resource.identifier}


def read_identity(data):
    if not isinstance(data, dict) or set(data) != {"adapter", "scope", "identifier"}:
        raise ValueError("Invalid identity")
    return Resource(data["adapter"], Scope(data["scope"]), data["identifier"])


def encode_document(document: Profile | Snapshot) -> bytes:
    if isinstance(document, Profile):
        data = {"version": 1, "kind": "profile", "name": document.name, "entries": [
            {"resource": identity(x.resource), "runtime": x.runtime.value if x.runtime is not None else None,
             "startup": x.startup.value if x.startup is not None else None} for x in document.entries]}
    elif isinstance(document, Snapshot):
        data = {"version": 1, "kind": "snapshot", "name": document.name,
                "captured_at": document.captured_at.isoformat(), "entries": [
            {"resource": identity(x.resource), "runtime": x.runtime.value, "startup": x.startup.value,
             "supported": sorted(a.value for a in x.supported)} for x in document.observations]}
    else:
        raise ValueError("Invalid document")
    raw = (json.dumps(data, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValueError("Document too large")
    return raw


def decode_document(raw: bytes) -> Profile | Snapshot:
    if len(raw) > MAX_BYTES:
        raise ValueError("Document too large")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Unsupported document version")
    kind = data.get("kind")
    keys = {"version", "kind", "name", "entries"}
    if kind == "snapshot":
        keys.add("captured_at")
    if kind not in ("profile", "snapshot") or set(data) != keys or not isinstance(data["entries"], list):
        raise ValueError("Invalid document schema")
    entries = []
    for item in data["entries"]:
        expected = {"resource", "runtime", "startup"}
        if kind == "snapshot":
            expected.add("supported")
        if not isinstance(item, dict) or set(item) != expected:
            raise ValueError("Invalid entry schema")
        resource = read_identity(item["resource"])
        if kind == "profile":
            entries.append(Desired(resource, None if item["runtime"] is None else Runtime(item["runtime"]),
                                   None if item["startup"] is None else Startup(item["startup"])))
        else:
            supported = item["supported"]
            if not isinstance(supported, list) or any(not isinstance(a, str) for a in supported) or len(set(supported)) != len(supported):
                raise ValueError("Invalid capabilities")
            entries.append(Observation(resource, Runtime(item["runtime"]), Startup(item["startup"]),
                                       frozenset(Action(a) for a in supported)))
    if kind == "profile":
        return Profile(data["name"], tuple(entries))
    if not isinstance(data["captured_at"], str):
        raise ValueError("Invalid timestamp")
    return Snapshot(data["name"], datetime.fromisoformat(data["captured_at"]), tuple(entries))
