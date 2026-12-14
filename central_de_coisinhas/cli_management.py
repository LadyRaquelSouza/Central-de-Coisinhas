"""Local configuration commands; no service executor."""
from dataclasses import asdict
import json
from .core import Resource, Scope, Runtime, Startup, Action, Policy
from .policy_edit import save as save_policy
from .registry import read_registry, write_registry, registry_path
from .profiles import Desired, Profile, capture, encode_document
from .guarded_planning import plan_guarded_profile, plan_guarded_restoration
from .document_store import DocumentStore
from .systemd import SystemdObserver


def add_commands(commands):
    register = commands.add_parser("register", help="Register a protected resource locally")
    register.add_argument("identifier")
    register.add_argument("--adapter", choices=("systemd", "xdg"), default="systemd")
    register.add_argument("--scope", choices=("user", "system"), default="user")
    policy = commands.add_parser("policy-set", help="Replace local policy; does not authorize execution")
    policy.add_argument("identifier")
    policy.add_argument("--adapter", choices=("systemd", "xdg"), default="systemd")
    policy.add_argument("--scope", choices=("user", "system"), default="user")
    choice = policy.add_mutually_exclusive_group(required=True)
    choice.add_argument("--protect", action="store_true")
    choice.add_argument("--allow", action="append", choices=tuple(a.value for a in Action))
    for kind in ("profile", "snapshot"):
        listing = commands.add_parser(kind + "-list")
        show = commands.add_parser(kind + "-show")
        show.add_argument("name")
        plan = commands.add_parser(kind + "-plan")
        plan.add_argument("name")
    profile = commands.add_parser("profile-create")
    profile.add_argument("name")
    profile.add_argument("identifier")
    profile.add_argument("--scope", choices=("user", "system"), default="user")
    profile.add_argument("--runtime", choices=("active", "inactive"))
    profile.add_argument("--startup", choices=("enabled", "disabled"))
    profile.add_argument("--replace", action="store_true")
    snapshot = commands.add_parser("snapshot-capture")
    snapshot.add_argument("name")


def handle(args, environment, home, emit):
    command = args.command
    path = registry_path(environment, home)
    if command == "register":
        resource = Resource(args.adapter, Scope(args.scope), args.identifier)
        registry = read_registry(path).register(resource)
        write_registry(path, registry)
        emit({"registered": asdict(resource), "protected": True})
        return 0
    if command == "policy-set":
        resource = Resource(args.adapter, Scope(args.scope), args.identifier)
        allowed = tuple(Action(a) for a in (args.allow or ()))
        if len(set(allowed)) != len(allowed):
            raise ValueError("Duplicate actions")
        policy = Policy(frozenset(allowed), args.protect)
        save_policy(path, resource, policy)
        emit({"resource": asdict(resource), "protected": policy.protected,
              "allowed": sorted(a.value for a in policy.allowed),
              "safe_for_mutation": False})
        return 0
    if not command.startswith(("profile-", "snapshot-")):
        return None
    kind = command.split("-", 1)[0]
    store = DocumentStore(environment, home, kind)
    if command.endswith("-list"):
        emit(store.names())
        return 0
    if command.endswith("-show"):
        emit(json.loads(encode_document(store.load(args.name))))
        return 0
    registry = read_registry(path)
    registered = {entry.resource for entry in registry.entries}
    if command == "profile-create":
        resource = Resource("systemd", Scope(args.scope), args.identifier)
        if resource not in registered:
            raise ValueError("Resource not registered")
        desired = Desired(resource, Runtime(args.runtime) if args.runtime else None,
                          Startup(args.startup) if args.startup else None)
        profile = Profile(args.name, (desired,))
        store.save(profile, replace=args.replace)
        emit({"saved": profile.name})
        return 0
    if command == "snapshot-capture":
        if not registered or any(r.adapter != "systemd" for r in registered):
            raise ValueError("Capture requires registered systemd resources only")
        observer = SystemdObserver()
        observations = tuple(observer.observe(r) for r in sorted(
            registered, key=lambda r: (r.scope.value, r.identifier)))
        snapshot = capture(args.name, observations)
        store.save(snapshot)
        emit({"saved": snapshot.name, "observations": len(observations)})
        return 0
    document = store.load(args.name)
    # No current operational evidence is collected here yet. Never assert completeness.
    plan = (plan_guarded_restoration(document, (), registry=registry) if kind == "snapshot"
            else plan_guarded_profile(document, (), registry=registry))
    emit(asdict(plan))
    return 0 if plan.permitted else 1
