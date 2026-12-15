"""Versioned local resource registry. No service mutations."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import stat
import tempfile
from .core import Action, Policy, Resource, Scope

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
    # Check ancestors before creating anything. Root-owned sticky directories
    # (e.g. /tmp) are allowed; other writable shared ancestors are rejected.
    # This is a preflight, not a race-proof descriptor-relative traversal.
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Unsafe storage path")
    for ancestor in reversed(path.parents):
        try:
            entry = ancestor.lstat()
        except FileNotFoundError:
            if not create:
                raise
            continue
        if (not stat.S_ISDIR(entry.st_mode) or entry.st_uid not in (0, os.getuid())
                or (entry.st_mode & 0o022 and not
                    (entry.st_uid == 0 and entry.st_mode & stat.S_ISVTX))):
            raise PermissionError("Unsafe storage ancestor")
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise PermissionError("Registry directory must be owned by user and mode 0700")


def read_registry(path: Path) -> Registry:
    try:
        private_directory(path.parent)
    except FileNotFoundError:
        return Registry()
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return Registry()
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1:
            raise PermissionError("Registry must be a private regular file")
        return decode(handle.read(MAX_BYTES + 1))


def write_registry(path: Path, registry: Registry, *, expected=None):
    """Atomic replacement under advisory lock, optionally comparing a snapshot."""
    from .storage_lock import writer_lock
    with writer_lock(path.parent, ".registry.lock"):
        if expected is not None and read_registry(path) != expected:
            raise ValueError("Registry changed; reload")
        _write_registry_locked(path, registry)


def update_registry(path: Path, transform):
    """Serialize read, transformation and publication for cooperating writers."""
    from .storage_lock import writer_lock
    with writer_lock(path.parent, ".registry.lock"):
        current = read_registry(path)
        updated = transform(current)
        if not isinstance(updated, Registry):
            raise ValueError("Invalid registry update")
        if updated != current:
            _write_registry_locked(path, updated)
        return updated


def _write_registry_locked(path: Path, registry: Registry):
    """Publish while holding the registry writer lock."""
    raw = encode(registry)
    private_directory(path.parent, create=True)
    read_registry(path)  # Refuse invalid or unsafe existing files.
    fd, name = tempfile.mkstemp(prefix=".registry-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            os.fchmod(handle.fileno(), 0o600)
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(name, path)
        directory_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        try:
            os.unlink(name)
        except FileNotFoundError:
            pass
