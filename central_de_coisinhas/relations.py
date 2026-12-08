"""Conservative read-only systemd relationship observations."""
from dataclasses import dataclass
import subprocess
from .core import Scope
from .inventory import valid_unit, Inventory
from .diagnostics import bounded_query

RELATIONS = (
    "Requires", "RequiredBy", "Wants", "WantedBy", "Requisite", "RequisiteOf",
    "BindsTo", "BoundBy", "PartOf", "ConsistsOf", "Conflicts", "ConflictedBy",
    "Triggers", "TriggeredBy", "Before", "After", "PropagatesStopTo",
    "StopPropagatedFrom", "Upholds", "UpheldBy",
)
PROPERTIES = ("Id", "Names", "LoadState", *RELATIONS)
MAX_UNITS = 32


@dataclass(frozen=True)
class Relation:
    scope: Scope
    source: str
    kind: str
    target: str


@dataclass(frozen=True)
class UnitRelations:
    scope: Scope
    requested: str
    canonical: str
    aliases: tuple[str, ...]
    load_state: str
    edges: tuple[Relation, ...]
    missing: tuple[str, ...]


@dataclass(frozen=True)
class RelationReport:
    observations: tuple[UnitRelations, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def relation_arguments(scope, name):
    if not isinstance(scope, Scope) or not isinstance(name, str) or not valid_unit(name):
        raise ValueError("Invalid unit identity")
    if name.rpartition(".")[0].endswith("@"):
        raise ValueError("Template has no concrete identity")
    return ("systemctl", "--user" if scope is Scope.USER else "--system",
            "--no-pager", "show", "--all",
            *("--property=" + key for key in PROPERTIES), "--", name)


def parse_relations(scope, requested, raw):
    relation_arguments(scope, requested)
    values = {}
    for line in raw.splitlines():
        if not line:
            continue
        key, sep, value = line.partition("=")
        if not sep or key not in PROPERTIES or key in values:
            raise ValueError("Unexpected or duplicate property")
        values[key] = value
    canonical = values.get("Id", "")
    aliases = tuple(values.get("Names", "").split())
    if (not valid_unit(canonical) or canonical not in aliases or requested not in aliases
            or len(set(aliases)) != len(aliases) or any(not valid_unit(x) for x in aliases)):
        raise ValueError("Unverified identity")
    if values.get("LoadState") != "loaded":
        raise ValueError("Unit not loaded")
    edges = []
    for kind in RELATIONS:
        targets = values.get(kind, "").split()
        if len(set(targets)) != len(targets) or any(not valid_unit(x) for x in targets):
            raise ValueError("Invalid relation target")
        edges.extend(Relation(scope, canonical, kind, target) for target in targets)
    missing = tuple(key for key in RELATIONS if key not in values)
    return UnitRelations(scope, requested, canonical, aliases, "loaded", tuple(edges), missing)


def collect_relations(inventory: Inventory, selected, runner=bounded_query):
    """Inspect an explicit bounded batch; never imply global graph completeness."""
    selected = tuple(selected)
    if not selected or len(selected) > MAX_UNITS or len(set(selected)) != len(selected):
        raise ValueError("Invalid selection size or duplicate unit")
    known = {(u.scope, u.name) for u in inventory.units}
    if not set(selected) <= known:
        raise ValueError("Selection outside inventory")
    observations, issues = [], list(inventory.issues)
    for scope, name in selected:
        try:
            result = runner(relation_arguments(scope, name))
            if result.returncode != 0:
                raise ValueError("Query failed")
            observation = parse_relations(scope, name, result.stdout)
        except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
            issues.append(f"{scope.value}:{name}:relations-unavailable")
            continue
        observations.append(observation)
        if observation.missing:
            issues.append(f"{scope.value}:{name}:properties-missing")
        if any((edge.scope, edge.target) not in known for edge in observation.edges):
            issues.append(f"{scope.value}:{name}:targets-outside-inventory")
    if set(selected) != known:
        issues.append("inventory-not-fully-inspected")
    return RelationReport(tuple(observations), tuple(issues))
