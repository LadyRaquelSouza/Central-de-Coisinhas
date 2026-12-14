"""Bounded D-Bus owner hints; no activation or communication inference."""
from dataclasses import dataclass
import json
import subprocess
from time import monotonic_ns
from .dbus_context import Scope, valid_name, DRIVER, MAX_SELECTION
from .dbus_collector import (arguments, parse_reply, run_query, _unique_object,
                             MAX_OUTPUT, TIMEOUT_NS)


@dataclass(frozen=True)
class Owner:
    name: str
    unique_name: str
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class Collection:
    scope: Scope
    bus_id: str | None
    owners: tuple[Owner, ...]
    unavailable: tuple[str, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def owner_arguments(scope, name):
    if not valid_name(name) or name == DRIVER:
        raise ValueError("Invalid selected name")
    return arguments(scope, "GetId")[:-1]+("GetNameOwner", "s", name)


def parse_owner(raw):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_OUTPUT:
        raise ValueError("Invalid reply")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Malformed reply") from exc
    if (not isinstance(value, dict) or set(value) != {"type", "data"}
            or value["type"] != "s" or not isinstance(value["data"], list)
            or len(value["data"]) != 1 or not valid_name(value["data"][0], True)):
        raise ValueError("Invalid owner reply")
    return value["data"][0]


def collect(scope, selected, runner=run_query, clock=monotonic_ns):
    if (not isinstance(scope, Scope) or not isinstance(selected, tuple)
            or not 1 <= len(selected) <= MAX_SELECTION
            or any(not valid_name(n) or n == DRIVER for n in selected)
            or len(set(selected)) != len(selected)):
        raise ValueError("Invalid selection")
    issues = ["dbus-owner-coverage-incomplete", "dbus-owner-connections-distinct",
              "dbus-owner-bus-provenance-unverified",
              "dbus-owner-continuity-unverified", "dbus-owner-not-consumption-proof"]
    owners = []
    unavailable = []
    try:
        started = clock()
        if type(started) is not int or started < 0:
            raise ValueError("Invalid clock")
        last = started

        def tick():
            nonlocal last
            now = clock()
            if type(now) is not int or now < last or now-started >= TIMEOUT_NS:
                raise ValueError("Deadline or clock failure")
            last = now
            return now

        def query(argv, parser):
            remaining = (TIMEOUT_NS-(tick()-started))/1e9
            raw = runner(argv, remaining)
            tick()
            return parser(raw)

        def bus_id():
            return query(arguments(scope, "GetId"), lambda raw: parse_reply(raw, "s"))

        first_bus = bus_id()
        for name in selected:
            before = tick()
            try:
                argv = owner_arguments(scope, name)
                first = query(argv, parse_owner)
                second = query(argv, parse_owner)
                if first != second:
                    issues.append("dbus-owner-changed")
                    unavailable.append(name)
                    continue
                owners.append(Owner(name, first, before, tick()))
            except (OSError, ValueError, subprocess.SubprocessError):
                unavailable.append(name)
                issues.append("dbus-owner-query-unavailable")
                tick()
        if bus_id() != first_bus:
            raise ValueError("Bus ID changed")
        tick()
        return Collection(scope, first_bus, tuple(owners), tuple(unavailable),
                          tuple(dict.fromkeys(issues)))
    except (OSError, ValueError, subprocess.SubprocessError):
        return Collection(scope, None, (), selected,
                          tuple(dict.fromkeys(issues+["dbus-owner-batch-unavailable"])))
