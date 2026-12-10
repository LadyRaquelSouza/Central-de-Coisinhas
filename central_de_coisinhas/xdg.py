"""Read-only XDG autostart inventory with conservative eligibility reporting."""
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Mapping
import configparser
import os
import re
import shutil
import stat
from itertools import islice

MAX_ENTRY_BYTES = 128 * 1024
MAX_DIRECTORY_ENTRIES = 4096
MAX_ROOTS = 16


class Eligibility(str, Enum):
    ELIGIBLE = "eligible"
    HIDDEN = "hidden"
    DESKTOP_EXCLUDED = "desktop-excluded"
    EXECUTABLE_MISSING = "executable-missing"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Entry:
    identifier: str
    source: Path
    user_override: bool
    eligibility: Eligibility
    name: str = ""
    read_ok: bool = True


def config_roots(environment: Mapping[str, str], home: Path) -> tuple[Path, ...]:
    """Resolve XDG config roots in precedence order; ignore relative values."""
    user = Path(environment.get("XDG_CONFIG_HOME") or home / ".config")
    if not user.is_absolute():
        user = home / ".config"
    raw = environment.get("XDG_CONFIG_DIRS") or "/etc/xdg"
    roots = [user]
    for value in raw.split(":"):
        if value and Path(value).is_absolute() and Path(value) not in roots:
            roots.append(Path(value))
    return tuple(roots)


def valid_id(identifier: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@+-]{0,246}\.desktop", identifier)) and ".." not in identifier


def inspect_entry(path: Path, user_override: bool, desktops: tuple[str, ...],
                  executable=shutil.which) -> Entry:
    """Interpret a limited subset; eligibility never proves actual execution."""
    def entry(state, name="", read_ok=True):
        return Entry(path.name, path, user_override, state, name, read_ok)

    parser = configparser.ConfigParser(interpolation=None, strict=True)
    parser.optionxform = str
    try:
        # Do not follow leaf symlinks or block opening a FIFO.
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_ENTRY_BYTES:
                return entry(Eligibility.UNKNOWN, read_ok=False)
            raw = handle.read(MAX_ENTRY_BYTES + 1)
        if len(raw) > MAX_ENTRY_BYTES:
            return entry(Eligibility.UNKNOWN, read_ok=False)
        parser.read_string(raw.decode("utf-8"))
        data = parser["Desktop Entry"]
    except (OSError, UnicodeError, configparser.Error, KeyError):
        return entry(Eligibility.UNKNOWN, read_ok=False)
    name = data.get("Name", "")
    hidden = data.get("Hidden", "false")
    if hidden == "true":
        return entry(Eligibility.HIDDEN, name)
    if hidden != "false" or data.get("Type") != "Application" or not data.get("Exec"):
        return entry(Eligibility.UNKNOWN, name)
    # Conditions and nonstandard activation keys are not evaluated.
    if any(key in data for key in ("AutostartCondition", "X-GNOME-Autostart-enabled",
                                   "X-KDE-autostart-condition", "X-KDE-autostart-phase",
                                   "X-KDE-autostart-after", "DBusActivatable")):
        return entry(Eligibility.UNKNOWN, name)
    if "OnlyShowIn" in data and "NotShowIn" in data:
        return entry(Eligibility.UNKNOWN, name)
    for key in ("OnlyShowIn", "NotShowIn"):
        if key in data:
            raw = data[key]
            if not desktops or "\\" in raw or not raw.endswith(";"):
                return entry(Eligibility.UNKNOWN, name)
            matches = bool(set(raw.split(";")) & set(desktops))
            if (key == "OnlyShowIn" and not matches) or (key == "NotShowIn" and matches):
                return entry(Eligibility.DESKTOP_EXCLUDED, name)
    if "TryExec" in data:
        value = data["TryExec"]
        if not value or "\\" in value or any(c.isspace() for c in value):
            return entry(Eligibility.UNKNOWN, name)
        if "/" in value and not Path(value).is_absolute():
            return entry(Eligibility.UNKNOWN, name)
        if not executable(value):
            return entry(Eligibility.EXECUTABLE_MISSING, name)
    return entry(Eligibility.ELIGIBLE, name)


@dataclass(frozen=True)
class Inventory:
    entries: tuple[Entry, ...]
    complete: bool


def discover(roots: tuple[Path, ...], desktops: tuple[str, ...] = (),
             executable=shutil.which) -> Inventory:
    """Select highest-priority entry by filename, including hidden overrides.

    A directory read error makes the inventory incomplete; lower-priority
    results must not be trusted for mutations in that case.
    """
    selected = {}
    complete = len(roots) <= MAX_ROOTS
    for index, root in enumerate(roots[:MAX_ROOTS]):
        try:
            paths = list(islice((root / "autostart").iterdir(), MAX_DIRECTORY_ENTRIES + 1))
            if len(paths) > MAX_DIRECTORY_ENTRIES:
                complete = False
                break
            paths.sort()
        except FileNotFoundError:
            continue
        except OSError:
            complete = False
            break
        for path in paths:
            if not path.name.endswith(".desktop"):
                continue
            if not valid_id(path.name):
                complete = False
                continue
            if path.name not in selected:
                selected[path.name] = inspect_entry(path, index == 0, desktops, executable)
                if not selected[path.name].read_ok:
                    complete = False
    return Inventory(tuple(selected[key] for key in sorted(selected)), complete)
