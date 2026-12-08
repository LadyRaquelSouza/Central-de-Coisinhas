"""Read-only platform hints and bounded capability probes; no authorization."""
from dataclasses import dataclass
from pathlib import Path
import os
import re
import shlex
import shutil
import subprocess
from .core import Scope
from .diagnostics import bounded_query

MAX_RELEASE = 65536
TOKEN = re.compile(r"[a-z0-9][a-z0-9._-]{0,127}")
KEYS = frozenset(("ID", "ID_LIKE", "VERSION_ID", "VARIANT_ID", "BUILD_ID"))


@dataclass(frozen=True)
class Distribution:
    identifier: str
    family: tuple[str, ...]
    version: str | None
    variant: str | None
    build: str | None = None


@dataclass(frozen=True)
class Environment:
    distribution: Distribution | None
    desktops: tuple[str, ...]
    session_type: str | None
    systemd_user: bool
    systemd_system: bool
    package_tools: tuple[str, ...]
    issues: tuple[str, ...]
    edition_evidence: tuple[str, ...] = ()

    @property
    def reference_platform(self):
        return self.distribution is not None and self.distribution.identifier == "garuda"

    @property
    def safe_for_mutation(self):
        return False


def parse_release(raw):
    if len(raw.encode("utf-8")) > MAX_RELEASE:
        raise ValueError("Release file too large")
    data = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or not re.fullmatch(r"[A-Z][A-Z0-9_]*", key):
            raise ValueError("Invalid release assignment")
        if key not in KEYS:
            continue
        if key in data:
            raise ValueError("Duplicate release key")
        parts = shlex.split(value, comments=False, posix=True)
        if len(parts) != 1:
            raise ValueError("Invalid release value")
        data[key] = parts[0]
    identifier = data.get("ID", "")
    family = tuple(data.get("ID_LIKE", "").split())
    version = data.get("VERSION_ID")
    variant = data.get("VARIANT_ID")
    build = data.get("BUILD_ID")
    if not TOKEN.fullmatch(identifier) or any(not TOKEN.fullmatch(v) for v in family):
        raise ValueError("Invalid distribution identity")
    if len(set(family)) != len(family):
        raise ValueError("Duplicate family")
    if any(v is not None and not TOKEN.fullmatch(v) for v in (version, variant, build)):
        raise ValueError("Invalid release metadata")
    return Distribution(identifier, family, version, variant, build)


def read_release(root=Path("/")):
    for path in (root / "etc/os-release", root / "usr/lib/os-release"):
        try:
            with path.open("rb") as handle:
                raw = handle.read(MAX_RELEASE + 1)
        except FileNotFoundError:
            # A broken /etc symlink is not an authoritative fallback.
            if path.is_symlink():
                raise ValueError("Broken release link")
            continue
        if len(raw) > MAX_RELEASE:
            raise ValueError("Release file too large")
        return parse_release(raw.decode("utf-8"))
    raise ValueError("Release file unavailable")


def manager_available(scope, runner):
    argv = ("systemctl", "--user" if scope is Scope.USER else "--system",
            "--no-pager", "show", "--property=Version", "--value")
    try:
        result = runner(argv)
        return result.returncode == 0 and bool(re.fullmatch(
            r"[0-9][A-Za-z0-9.+~_() -]{0,127}", result.stdout.strip()))
    except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
        return False


def garuda_edition_evidence(distribution, tools, runner):
    """Presence of a known settings package, not proof of original ISO."""
    if distribution is None or distribution.identifier != "garuda" or "pacman" not in tools:
        return ()
    try:
        result = runner(("pacman", "-Q", "--", "garuda-dr460nized"))
        if result.returncode == 0 and re.fullmatch(
                r"garuda-dr460nized [A-Za-z0-9][A-Za-z0-9.+_:-]{0,127}", result.stdout.strip()):
            return ("garuda-dr460nized",)
    except (OSError, subprocess.SubprocessError, ValueError, UnicodeError):
        pass
    return ()


def detect(root=Path("/"), environment=None, runner=bounded_query, executable=shutil.which):
    env = os.environ if environment is None else environment
    issues = []
    try:
        distribution = read_release(root)
    except (OSError, ValueError, UnicodeError):
        distribution = None
        issues.append("distribution-unavailable")
    raw = env.get("XDG_CURRENT_DESKTOP", "").lower().split(":")
    desktops = tuple(dict.fromkeys(x for x in raw if x in
        ("kde", "gnome", "xfce", "lxqt", "cinnamon", "mate", "sway", "hyprland", "cosmic")))
    session = env.get("XDG_SESSION_TYPE")
    if session not in ("wayland", "x11", "tty"):
        session = None
    user = manager_available(Scope.USER, runner)
    system = manager_available(Scope.SYSTEM, runner)
    if not user:
        issues.append("systemd-user-unavailable")
    if not system:
        issues.append("systemd-system-unavailable")
    tools = tuple(name for name in ("pacman", "apt", "dnf", "zypper") if executable(name))
    return Environment(distribution, desktops, session, user, system, tools, tuple(issues),
                       garuda_edition_evidence(distribution, tools, runner))
