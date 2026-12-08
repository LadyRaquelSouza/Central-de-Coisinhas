"""Opt-in local audit; raw reports are private and not distribution contracts."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from .environment import detect
from .inventory import discover_units
from .relations import collect_relations, MAX_UNITS
from .diagnostics import bounded_query
from .xdg import discover, config_roots
from .core import Scope
from .registry import private_directory

MAX_REPORT = 4 * 1024 * 1024
PACKAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9@._+-]{0,127}")


def packages(runner):
    result = runner(("pacman", "-Qq"))
    names = result.stdout.splitlines()
    if result.returncode or len(names) > 20000 or any(not PACKAGE.fullmatch(n) for n in names) or len(set(names)) != len(names):
        raise ValueError("Package inventory unavailable")
    return sorted(names)


def collect(*, environment=None, home=None, root=Path("/"), runner=bounded_query,
            executable=shutil.which, include_packages=False, include_units=False,
            include_xdg=False, selected=()):
    env = dict(os.environ if environment is None else environment)
    home = Path.home() if home is None else home
    selected = tuple(selected)
    if selected and not include_units:
        raise ValueError("Relations require unit inventory")
    if len(selected) > MAX_UNITS:
        raise ValueError("Too many selected units")
    platform = detect(root, env, runner, executable)
    report = {"schema_version": 1, "classification": "private-local-audit",
              "environment": asdict(platform), "issues": list(platform.issues)}
    if include_packages:
        try:
            if "pacman" not in platform.package_tools:
                raise ValueError("Pacman unavailable")
            report["installed_packages"] = packages(runner)
        except (OSError, subprocess.SubprocessError, ValueError):
            report["issues"].append("packages-unavailable")
    if include_units:
        inventory = discover_units(runner)
        report["units"] = [asdict(u) for u in inventory.units]
        report["issues"].extend(inventory.issues)
        if selected:
            relations = collect_relations(inventory, selected, runner)
            report["relations"] = [asdict(o) for o in relations.observations]
            report["issues"].extend(relations.issues)
    if include_xdg:
        # No paths, names, command lines or desktop entry contents exported.
        desktops = tuple(env.get("XDG_CURRENT_DESKTOP", "").split(":"))
        inventory = discover(config_roots(env, home), desktops, executable)
        report["autostart"] = [{"identifier": e.identifier, "user_override": e.user_override,
                                "eligibility": e.eligibility.value} for e in inventory.entries]
        if not inventory.complete:
            report["issues"].append("xdg-incomplete")
    return report


def save_private(report, directory):
    raw = (json.dumps(report, ensure_ascii=True, indent=2) + "\n").encode()
    if len(raw) > MAX_REPORT:
        raise ValueError("Audit report exceeds limit")
    private_directory(directory, create=True)
    path = directory / "audit.json"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        path.unlink()
        raise
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Private local distribution audit; do not publish raw output")
    parser.add_argument("--private-dir", required=True, type=Path)
    parser.add_argument("--confirm-private", action="store_true")
    parser.add_argument("--packages", action="store_true")
    parser.add_argument("--units", action="store_true")
    parser.add_argument("--xdg", action="store_true")
    parser.add_argument("--relation", action="append", default=[], metavar="SCOPE:UNIT")
    args = parser.parse_args(argv)
    if not args.confirm_private or not args.private_dir.is_absolute():
        parser.error("Explicit private collection consent and absolute directory required")
    try:
        selected = tuple((Scope(value.split(":", 1)[0]), value.split(":", 1)[1])
                         for value in args.relation)
        # Refuse an existing report before doing work.
        if (args.private_dir / "audit.json").exists():
            raise FileExistsError("Audit already exists")
        report = collect(include_packages=args.packages, include_units=args.units,
                         include_xdg=args.xdg, selected=selected)
        save_private(report, args.private_dir)
    except (OSError, ValueError, IndexError, RecursionError):
        print("Auditoria não concluída; verifique seleção e diretório privado.", file=sys.stderr)
        return 1
    print("Inventário privado salvo. Não publique o arquivo bruto.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
