"""D-Bus connection PID hints with bracketed local process observations."""
from dataclasses import dataclass
import json
import subprocess
from time import monotonic_ns
from .consumer_evidence import Consumer
from .dbus_context import Scope, valid_name, DRIVER, MAX_SELECTION
from .dbus_collector import (arguments, parse_reply, run_query, _unique_object,
                             MAX_OUTPUT, TIMEOUT_NS)
from .dbus_owners import owner_arguments, parse_owner
from .process_identity import validate_pid, parse_stat, read_stat


@dataclass(frozen=True)
class Candidate:
    name: str
    unique_name: str
    identity: Consumer
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class Collection:
    scope: Scope
    bus_id: str | None
    candidates: tuple[Candidate, ...]
    unavailable: tuple[str, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def pid_arguments(scope, unique_name):
    if not valid_name(unique_name, True):
        raise ValueError("Invalid unique name")
    return arguments(scope, "GetId")[:-1]+(
        "GetConnectionUnixProcessID", "s", unique_name)


def parse_pid(raw):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_OUTPUT:
        raise ValueError("Invalid reply")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Malformed reply") from exc
    if (not isinstance(value, dict) or set(value) != {"type", "data"}
            or value["type"] != "u" or not isinstance(value["data"], list)
            or len(value["data"]) != 1):
        raise ValueError("Invalid PID reply")
    pid = value["data"][0]
    validate_pid(pid)
    return pid


def collect(scope, selected, runner=run_query, stat_reader=read_stat,
            clock=monotonic_ns):
    if (not isinstance(scope, Scope) or not isinstance(selected, tuple)
            or not 1 <= len(selected) <= MAX_SELECTION
            or any(not valid_name(n) or n == DRIVER for n in selected)
            or len(set(selected)) != len(selected)):
        raise ValueError("Invalid selection")
    issues = ["dbus-process-coverage-incomplete",
              "dbus-process-connections-distinct",
              "dbus-process-bus-provenance-unverified",
              "dbus-process-pid-namespace-unverified",
              "dbus-process-boot-continuity-unverified",
              "dbus-process-credentials-not-current-owner-proof",
              "dbus-process-not-consumption-proof"]
    candidates, unavailable = [], []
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
            result = parser(runner(argv, remaining))
            tick()
            return result

        def bus_id():
            return query(arguments(scope, "GetId"), lambda raw: parse_reply(raw, "s"))

        first_bus = bus_id()
        for name in selected:
            before = tick()
            try:
                owner_argv = owner_arguments(scope, name)
                owner = query(owner_argv, parse_owner)
                pid_argv = pid_arguments(scope, owner)
                pid = query(pid_argv, parse_pid)
                first = parse_stat(pid, stat_reader(pid))
                tick()
                repeated_pid = query(pid_argv, parse_pid)
                repeated_owner = query(owner_argv, parse_owner)
                second = parse_stat(pid, stat_reader(pid))
                finished = tick()
                if (pid != repeated_pid or owner != repeated_owner
                        or first != second):
                    issues.append("dbus-process-sample-changed")
                    unavailable.append(name)
                    continue
                candidates.append(Candidate(name, owner, first, before, finished))
            except (OSError, ValueError, subprocess.SubprocessError):
                unavailable.append(name)
                issues.append("dbus-process-query-unavailable")
                tick()
        if bus_id() != first_bus:
            raise ValueError("Bus ID changed")
        tick()
        return Collection(scope, first_bus, tuple(candidates), tuple(unavailable),
                          tuple(dict.fromkeys(issues)))
    except (OSError, ValueError, subprocess.SubprocessError):
        return Collection(scope, None, (), selected,
                          tuple(dict.fromkeys(issues+["dbus-process-batch-unavailable"])))
