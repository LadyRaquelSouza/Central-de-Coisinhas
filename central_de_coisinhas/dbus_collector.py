"""Bounded read-only D-Bus driver queries, without service activation."""
from dataclasses import dataclass
import json
import os
import selectors
import subprocess
from .command_origin import prepare
from time import monotonic_ns
from .dbus_context import Scope, Snapshot, Review, review, valid_bus_id, MAX_NAMES

MAX_OUTPUT = 2 * 1024 * 1024
TIMEOUT_NS = 4_000_000_000
METHODS = ("GetId", "ListNames", "ListActivatableNames")


@dataclass(frozen=True)
class Collection:
    context: Review | None
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def arguments(scope, method):
    if not isinstance(scope, Scope) or method not in METHODS:
        raise ValueError("Unsupported driver query")
    return ("busctl", "--system" if scope is Scope.SYSTEM else "--user",
            "--no-pager", "--auto-start=no", "--allow-interactive-authorization=no",
            "--json=short", "call", "org.freedesktop.DBus",
            "/org/freedesktop/DBus", "org.freedesktop.DBus", method)


def run_query(argv, timeout):
    """Cap stdout while reading, rather than after unbounded capture."""
    if type(timeout) not in (int, float) or not 0 < timeout <= TIMEOUT_NS / 1e9:
        raise ValueError("Invalid timeout")
    # Accept only the exact driver calls constructed by this module and its
    # owner/PID helpers. Do not expose a general subprocess runner.
    from .dbus_context import valid_name, DRIVER
    if not isinstance(argv, tuple) or len(argv) not in (11, 13):
        raise ValueError("Invalid driver command")
    scope = {"--system": Scope.SYSTEM, "--user": Scope.SESSION}.get(argv[1])
    if scope is None or argv[:10] != arguments(scope, "GetId")[:10]:
        raise ValueError("Invalid driver command")
    method = argv[10]
    if len(argv) == 11:
        if method not in METHODS:
            raise ValueError("Unsupported driver method")
    elif (argv[11] != "s" or
          not ((method == "GetNameOwner" and valid_name(argv[12]) and argv[12] != DRIVER)
               or (method == "GetConnectionUnixProcessID" and valid_name(argv[12], True)))):
        raise ValueError("Unsupported driver method or argument")
    # Explicit busctl reply timeout complements the outer process deadline.
    # Round down to whole microseconds; never send zero (default timeout).
    micros = int(timeout * 1_000_000)
    if micros < 1:
        raise TimeoutError("Driver query budget exhausted")
    command = (*argv[:2], "--timeout=" + str(micros) + "us", *argv[2:])
    command, env = prepare(command)
    deadline = monotonic_ns() + int(timeout * 1e9)
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          stdin=subprocess.DEVNULL, shell=False, env=env, cwd="/") as child:
        try:
            chunks = bytearray()
            with selectors.DefaultSelector() as selector:
                selector.register(child.stdout, selectors.EVENT_READ)
                while True:
                    remaining = (deadline-monotonic_ns()) / 1e9
                    if remaining <= 0 or not selector.select(remaining):
                        raise TimeoutError("Driver query timed out")
                    data = os.read(child.stdout.fileno(), min(65536, MAX_OUTPUT+1-len(chunks)))
                    if not data:
                        break
                    chunks.extend(data)
                    if len(chunks) > MAX_OUTPUT:
                        raise ValueError("Driver output limit")
            remaining = (deadline-monotonic_ns()) / 1e9
            if remaining <= 0 or child.wait(timeout=remaining) != 0:
                raise ValueError("Driver query failed")
            if monotonic_ns() >= deadline:
                raise TimeoutError("Driver query timed out")
            return bytes(chunks)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def parse_reply(raw, signature):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_OUTPUT:
        raise ValueError("Invalid output")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Malformed output") from exc
    if (not isinstance(value, dict) or set(value) != {"type", "data"}
            or value["type"] != signature or not isinstance(value["data"], list)
            or len(value["data"]) != 1):
        raise ValueError("Unexpected reply signature")
    result = value["data"][0]
    if signature == "s" and valid_bus_id(result):
        return result.lower()
    if (signature == "as" and isinstance(result, list) and len(result) <= MAX_NAMES
            and all(isinstance(x, str) for x in result)):
        return tuple(result)
    raise ValueError("Invalid driver reply")


def collect(scope, selected, runner=run_query, clock=monotonic_ns):
    """Separate short-lived connections; matching bus IDs are only hints."""
    # Validate selection before any external query.
    review(Snapshot(scope, "0"*32, (), (), 0, 0), selected, 0)
    issues = ("dbus-collection-connections-distinct",
              "dbus-collection-bus-continuity-unverified",
              "dbus-collection-endpoint-provenance-unverified")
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

        def query(method, signature):
            remaining = (TIMEOUT_NS-(tick()-started))/1e9
            result = parse_reply(runner(arguments(scope, method), remaining), signature)
            tick()
            return result

        first = query("GetId", "s")
        owned = query("ListNames", "as")
        activatable = query("ListActivatableNames", "as")
        if query("GetId", "s") != first:
            raise ValueError("Bus ID changed")
        finished = tick()
        result = review(Snapshot(scope, first, owned, activatable, started, finished),
                        selected, finished)
        return Collection(result, issues+result.issues)
    except (OSError, ValueError, subprocess.SubprocessError):
        return Collection(None, issues+("dbus-collection-unavailable",))
