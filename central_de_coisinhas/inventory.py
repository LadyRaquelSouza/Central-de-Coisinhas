"""Read-only systemd inventory. Visibility is never authorization."""
from dataclasses import dataclass
import re
import subprocess
from .core import Scope
from .diagnostics import bounded_query

UNIT_TYPES = frozenset(("service", "socket", "target", "timer", "path", "mount",
                        "automount", "swap", "device", "slice", "scope"))
# Preserve literal escaped identity; never decode or normalize it.
UNIT_PATTERN = re.compile(r"(?:[A-Za-z0-9_:.@-]|\\x[0-9a-fA-F]{2})+")


def valid_unit(name):
    return (isinstance(name, str) and 1 <= len(name) <= 255
            and bool(UNIT_PATTERN.fullmatch(name))
            and (not name.startswith("-") or name in ("-.mount", "-.slice"))
            and name.rpartition(".")[2] in UNIT_TYPES)


@dataclass(frozen=True)
class Unit:
    scope: Scope
    name: str
    file_state: str | None = None
    load_state: str | None = None
    active_state: str | None = None
    sub_state: str | None = None


@dataclass(frozen=True)
class Inventory:
    units: tuple[Unit, ...]
    issues: tuple[str, ...]

    @property
    def lists_available(self):
        return not self.issues

    @property
    def safe_for_mutation(self):
        # Inventory does not establish dependencies or consumer safety.
        return False


def arguments(scope, installed):
    if not isinstance(scope, Scope):
        raise ValueError("Invalid scope")
    return ("systemctl", "--user" if scope is Scope.USER else "--system",
            "--no-pager", "--no-legend", "--plain", "--full",
            "list-unit-files" if installed else "list-units", "--all")


def parse_list(raw, installed):
    rows = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        fields = line.split()
        minimum = 2 if installed else 4
        if len(fields) < minimum or not valid_unit(fields[0]):
            raise ValueError("Unrecognized unit inventory row")
        name = fields[0]
        if name in rows:
            raise ValueError("Duplicate unit inventory row")
        states = fields[1:2] if installed else fields[1:4]
        if any(not re.fullmatch(r"[a-z][a-z0-9-]*", s) for s in states):
            raise ValueError("Invalid unit state")
        rows[name] = tuple(states)
    return rows


def discover_units(runner=bounded_query):
    units, issues = [], []
    for scope in (Scope.USER, Scope.SYSTEM):
        lists = []
        for installed in (True, False):
            label = "installed" if installed else "loaded"
            try:
                result = runner(arguments(scope, installed))
                if result.returncode != 0:
                    raise ValueError("Query failed")
                rows = parse_list(result.stdout, installed)
            except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
                issues.append(f"{scope.value}:{label}:unavailable")
                rows = {}
            lists.append(rows)
        files, loaded = lists
        for name in sorted(files.keys() | loaded.keys()):
            state = files.get(name, (None,))[0]
            load, active, sub = loaded.get(name, (None, None, None))
            units.append(Unit(scope, name, state, load, active, sub))
    return Inventory(tuple(units), tuple(issues))
