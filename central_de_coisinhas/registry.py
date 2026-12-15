"""Versioned local resource registry. No service mutations."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
from .core import Action, Policy, Resource, Scope
from .private_storage import private_dir_fd, read_private, atomic_replace

VERSION = 1
MAX_BYTES = 1024 * 1024


@dataclass(frozen=True)
class Registration:
    resource: Resource
    policy: Policy = Policy()

    def __post_init__(self):
        if not isinstance(self.resource, Resource) or not isinstance(self.policy, Policy):
            raise ValueError("Invalid registration")
        r = self.resource
        if r.adapter == "systemd":
            if not r.identifier.endswith((".service", ".socket")) or r.identifier.endswith(("@.service", "@.socket")):
                raise ValueError("Unsupported unit")
        elif r.adapter == "xdg":
            if r.scope is not Scope.USER or not r.identifier.endswith(".desktop"):
                raise ValueError("Unsupported XDG resource")
            if self.policy.allowed - {Action.ENABLE, Action.DISABLE}:
                raise ValueError("Unsupported XDG action")
        else:
            raise ValueError("Unsupported adapter")


@dataclass(frozen=True)
class Registry:
    entries: tuple[Registration, ...] = ()

    def __post_init__(self):
        if not isinstance(self.entries, tuple) or any(not isinstance(x, Registration) for x in self.entries):
            raise ValueError("Invalid entries")
        if len({x.resource for x in self.entries}) != len(self.entries):
            raise ValueError("Duplicate resource")

    def register(self, resource: Resource) -> "Registry":
        if any(x.resource == resource for x in self.entries):
            raise ValueError("Already registered")
        return Registry(self.entries + (Registration(resource),))

    def policy_for(self, resource: Resource) -> Policy:
        return next((x.policy for x in self.entries if x.resource == resource), Policy())


def encode(registry: Registry) -> bytes:
    data = {"version": VERSION, "entries": [
        {"adapter": x.resource.adapter, "scope": x.resource.scope.value,
         "identifier": x.resource.identifier, "protected": x.policy.protected,
         "allowed": sorted(a.value for a in x.policy.allowed)}
        for x in registry.entries]}
    raw = (json.dumps(data, indent=2, ensure_ascii=True) + "\n").encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValueError("Registry too large")
    return raw


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def decode(raw: bytes) -> Registry:
    if len(raw) > MAX_BYTES:
        raise ValueError("Registry too large")
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or set(data) != {"version", "entries"}:
        raise ValueError("Invalid registry schema")
    if type(data["version"]) is not int or data["version"] != VERSION or not isinstance(data["entries"], list):
        raise ValueError("Unsupported registry version or entries")
    entries = []
    for item in data["entries"]:
        if not isinstance(item, dict) or set(item) != {"adapter", "scope", "identifier", "protected", "allowed"}:
            raise ValueError("Invalid registration schema")
        allowed = item["allowed"]
        if not isinstance(allowed, list) or any(not isinstance(a, str) for a in allowed):
            raise ValueError("Invalid actions")
        if len(set(allowed)) != len(allowed):
            raise ValueError("Duplicate action")
        resource = Resource(item["adapter"], Scope(item["scope"]), item["identifier"])
        entries.append(Registration(resource, Policy(frozenset(Action(a) for a in allowed), item["protected"])))
    return Registry(tuple(entries))


def registry_path(environment, home: Path) -> Path:
    base = Path(environment.get("XDG_CONFIG_HOME") or home / ".config")
    if not base.is_absolute():
        base = home / ".config"
    return base / "central-de-coisinhas" / "registry.json"


def private_directory(path: Path, create=False):
    """Validate directory components; legacy callers still reopen by path."""
    with private_dir_fd(path, create=create):
        pass


def _read_registry_at(fd, name):
    try:
        raw = read_private(fd, name, MAX_BYTES)
    except FileNotFoundError:
        return Registry()
    return decode(raw)


def read_registry(path: Path) -> Registry:
    try:
        with private_dir_fd(path.parent) as fd:
            return _read_registry_at(fd, path.name)
    except FileNotFoundError:
        return Registry()


def write_registry(path: Path, registry: Registry, *, expected=None):
    """Replace within the same directory descriptor as the writer lock."""
    from .storage_lock import writer_lock
    with writer_lock(path.parent, ".registry.lock") as fd:
        current = _read_registry_at(fd, path.name)
        if expected is not None and current != expected:
            raise ValueError("Registry changed; reload")
        atomic_replace(fd, path.name, encode(registry))


def update_registry(path: Path, transform):
    """Serialize read, transformation and publication on one pinned directory."""
    from .storage_lock import writer_lock
    with writer_lock(path.parent, ".registry.lock") as fd:
        current = _read_registry_at(fd, path.name)
        updated = transform(current)
        if not isinstance(updated, Registry):
            raise ValueError("Invalid registry update")
        if updated != current:
            atomic_replace(fd, path.name, encode(updated))
        return updated
