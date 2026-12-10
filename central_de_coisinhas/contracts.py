"""Strict declarative distribution contracts. Never grant authority."""
from dataclasses import dataclass
from datetime import date
import json
import re
from .core import Resource, Scope
from .registry import Registration, unique_object
from .environment import TOKEN
from .xdg import valid_id

MAX_BYTES = 512 * 1024
CAPABILITIES = frozenset(("systemd-user", "systemd-system", "pacman", "kde"))


@dataclass(frozen=True)
class Protection:
    resource: Resource
    reason: str


@dataclass(frozen=True)
class AdditionalDependency:
    dependent: Resource
    required: Resource
    reason: str


@dataclass(frozen=True)
class Contract:
    contract_id: str
    distribution_id: str
    versions: tuple[str | None, ...]
    variants: tuple[str | None, ...]
    capabilities: tuple[str, ...]
    protections: tuple[Protection, ...]
    dependencies: tuple[AdditionalDependency, ...]
    native_packages: tuple[str, ...]
    references: tuple[str, ...]
    schema_version: int = 1
    revision: int | None = None
    reviewed_on: date | None = None
    provenance: tuple[tuple[str, str], ...] = ()
    builds: tuple[str | None, ...] | None = None


def fields(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise ValueError("Unexpected contract fields")
    return value


def token(value):
    if not isinstance(value, str) or not TOKEN.fullmatch(value):
        raise ValueError("Invalid token")
    return value


def sequence(value, limit, convert, minimum=0):
    if not isinstance(value, list) or not minimum <= len(value) <= limit:
        raise ValueError("Invalid contract array")
    return tuple(convert(item) for item in value)


def unique(items):
    if len(set(items)) != len(items):
        raise ValueError("Duplicate contract entry")
    return items


def text_reason(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 256 or not value.strip() or not value.isprintable():
        raise ValueError("Invalid reason")
    return value


def resource(value, schema=1):
    fields(value, "scope identifier adapter" if schema == 3 else "scope identifier")
    adapter = value["adapter"] if schema == 3 else "systemd"
    if not isinstance(adapter, str) or adapter not in ("systemd", "xdg"):
        raise ValueError("Unknown resource adapter")
    r = Resource(adapter, Scope(value["scope"]), value["identifier"])
    if adapter == "xdg" and not valid_id(r.identifier):
        raise ValueError("Invalid XDG identity")
    Registration(r)
    return r


def protection(value, schema=1):
    fields(value, "resource reason")
    return Protection(resource(value["resource"], schema), text_reason(value["reason"]))


def dependency(value, schema=1):
    fields(value, "dependent required reason")
    a, b = resource(value["dependent"], schema), resource(value["required"], schema)
    if a.adapter != "systemd" or b.adapter != "systemd":
        raise ValueError("XDG dependencies not supported")
    if a == b:
        raise ValueError("Self dependency")
    return AdditionalDependency(a, b, text_reason(value["reason"]))


def capability(value):
    if not isinstance(value, str) or value not in CAPABILITIES:
        raise ValueError("Unknown capability")
    return value


def package(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9@._+-]{0,127}", value):
        raise ValueError("Invalid package name")
    return value


def reference(value):
    if not isinstance(value, str) or len(value) > 512 or not value.isprintable() or not re.fullmatch(r"https://[^\s]+", value):
        raise ValueError("Invalid reference")
    return value


def revision_number(value):
    if type(value) is not int or not 1 <= value <= 2147483647:
        raise ValueError("Invalid contract revision")
    return value


def review_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Invalid review date")
    return date.fromisoformat(value)


def source(value):
    fields(value, "url revision")
    return (reference(value["url"]), token(value["revision"]))


def decode_contract(raw: bytes) -> Contract:
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("Invalid contract size")
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (RecursionError, UnicodeError) as exc:
        raise ValueError("Invalid contract encoding") from exc
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] not in (1, 2, 3):
        raise ValueError("Unsupported schema")
    schema = data["schema_version"]
    common = "schema_version contract_id distribution capabilities protected_resources additional_dependencies native_packages references"
    fields(data, common if schema == 1 else common + " revision reviewed_on provenance")
    dist = fields(data["distribution"], "id versions variants" if schema == 1 else "id versions variants builds")
    nullable = lambda v: None if v is None else token(v)
    protections = sequence(data["protected_resources"], 1024, lambda item: protection(item, schema))
    unique(tuple(p.resource for p in protections))
    dependencies = sequence(data["additional_dependencies"], 1024, lambda item: dependency(item, schema))
    unique(tuple((d.dependent, d.required) for d in dependencies))
    return Contract(token(data["contract_id"]), token(dist["id"]),
        unique(sequence(dist["versions"], 64, nullable, 1)),
        unique(sequence(dist["variants"], 64, nullable, 1)),
        unique(sequence(data["capabilities"], 4, capability)),
        protections, dependencies,
        unique(sequence(data["native_packages"], 2048, package)),
        unique(sequence(data["references"], 64, reference)),
        schema_version=schema,
        revision=revision_number(data["revision"]) if schema >= 2 else None,
        reviewed_on=review_date(data["reviewed_on"]) if schema >= 2 else None,
        provenance=unique(sequence(data["provenance"], 64, source, 1)) if schema >= 2 else (),
        builds=unique(sequence(dist["builds"], 64, nullable, 1)) if schema >= 2 else None)
