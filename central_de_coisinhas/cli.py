"""First CLI slice: explicit, local read-only queries."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
from . import __version__
from .core import Resource, Scope, Runtime
from .systemd import SystemdObserver
from .xdg import config_roots, discover
from .metrics import sample
from .diagnostics import unit_memory, unit_logs, MAX_LINES
from .registry import read_registry, registry_path
from .cli_management import add_commands, handle
from .cli_inspection import add_command, handle_inspection


def unit_options(parser):
    parser.add_argument("identifier")
    parser.add_argument("--scope", choices=("user", "system"), default="user")


def build_parser():
    parser = argparse.ArgumentParser(description="Central de Coisinhas")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command")
    for name, help_text in (("status", "Observe a systemd unit"),
                            ("memory", "Read unit memory"),
                            ("logs", "Read recent visible journal entries")):
        command = commands.add_parser(name, help=help_text)
        unit_options(command)
        if name == "logs":
            command.add_argument("--lines", type=int, choices=range(1, MAX_LINES + 1),
                                 metavar="1..200", default=50)
    commands.add_parser("metrics", help="Read system memory and swap occupancy")
    commands.add_parser("autostart", help="Inspect XDG autostart entries")
    commands.add_parser("registry", help="List locally registered resources")
    add_commands(commands)
    add_command(commands)
    return parser


def emit(value):
    print(json.dumps(value, ensure_ascii=True, indent=2))


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    try:
        if args.command == "inspect":
            return handle_inspection(args, emit)
        managed = handle(args, os.environ, Path.home(), emit)
        if managed is not None:
            return managed
        if args.command in ("status", "memory", "logs"):
            resource = Resource("systemd", Scope(args.scope), args.identifier)
            if args.command == "status":
                obs = SystemdObserver().observe(resource)
                emit({"resource": asdict(resource), "runtime": obs.runtime,
                      "startup": obs.startup, "supported": sorted(a.value for a in obs.supported)})
                return 1 if obs.runtime is Runtime.UNAVAILABLE else 0
            if args.command == "memory":
                result = unit_memory(resource)
                emit(asdict(result))
                return 1 if result.bytes_used is None else 0
            result = unit_logs(resource, args.lines)
            emit(asdict(result))
            return 0 if result.available else 1
        if args.command == "metrics":
            m = sample().memory
            emit({**asdict(m), "swap_used": m.swap_used})
        elif args.command == "autostart":
            roots = config_roots(os.environ, Path.home())
            desktops = tuple(x for x in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":") if x)
            inventory = discover(roots, desktops)
            emit({"complete": inventory.complete, "entries": [
                {"identifier": e.identifier, "name": e.name,
                 "user_override": e.user_override, "eligibility": e.eligibility}
                for e in inventory.entries]})
            return 0 if inventory.complete else 1
        elif args.command == "registry":
            registry = read_registry(registry_path(os.environ, Path.home()))
            emit([{"resource": asdict(e.resource), "protected": e.policy.protected,
                   "allowed": sorted(a.value for a in e.policy.allowed)} for e in registry.entries])
        return 0
    except (OSError, ValueError, UnicodeError, RecursionError):
        print("Query unavailable or invalid local data.", file=sys.stderr)
        return 1
