"""Bounded, read-only diagnostics for individual systemd units."""
from dataclasses import dataclass
import os
import subprocess
from .command_origin import prepare
import selectors
import time
from .core import Resource, Scope
from .systemd import CommandResult, query_arguments

MAX_OUTPUT = 256 * 1024
MAX_LINES = 200
TIMEOUT = 10


def bounded_query(argv: tuple[str, ...]) -> CommandResult:
    """Cap bytes read from the child, not just bytes displayed."""
    argv, env = prepare(argv)
    deadline = time.monotonic() + TIMEOUT
    with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          stdin=subprocess.DEVNULL, shell=False, env=env, cwd="/") as proc:
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(proc.stdout, selectors.EVENT_READ)
                data = bytearray()
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0 or not selector.select(remaining):
                        raise subprocess.TimeoutExpired(argv, TIMEOUT)
                    chunk = os.read(proc.stdout.fileno(), min(8192, MAX_OUTPUT + 1 - len(data)))
                    if not chunk:
                        break
                    data.extend(chunk)
                    if len(data) > MAX_OUTPUT:
                        raise ValueError("Diagnostic output exceeds limit")
            code = proc.wait(timeout=max(0, deadline - time.monotonic()))
            return CommandResult(code, data.decode("utf-8", errors="replace"))
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


@dataclass(frozen=True)
class MemoryResult:
    bytes_used: int | None
    reason: str


@dataclass(frozen=True)
class LogResult:
    lines: tuple[str, ...]
    available: bool
    reason: str


def memory_arguments(resource: Resource):
    base = query_arguments(resource)
    return (*base[:4], "--property=Id", "--property=LoadState",
            "--property=MemoryCurrent", "--", resource.identifier)


def unit_memory(resource: Resource, runner=bounded_query) -> MemoryResult:
    argv = memory_arguments(resource)
    try:
        result = runner(argv)
        if result.returncode != 0 or len(result.stdout) > MAX_OUTPUT:
            return MemoryResult(None, "Query failed or output too large")
        values = {}
        for line in result.stdout.splitlines():
            key, sep, value = line.partition("=")
            if sep and key in ("Id", "LoadState", "MemoryCurrent"):
                if key in values:
                    return MemoryResult(None, "Duplicate property")
                values[key] = value
        if values.get("Id") != resource.identifier or values.get("LoadState") != "loaded":
            return MemoryResult(None, "Unit identity unavailable")
        value = values.get("MemoryCurrent", "")
        if not value.isascii() or not value.isdecimal() or len(value) > 20:
            return MemoryResult(None, "Memory accounting unavailable")
        number = int(value)
        if number >= 2**64 - 1:
            return MemoryResult(None, "Memory accounting unavailable")
        return MemoryResult(number, "Current cgroup memory")
    except (OSError, subprocess.SubprocessError, UnicodeError, ValueError):
        return MemoryResult(None, "Query unavailable")


def log_arguments(resource: Resource, lines: int):
    query_arguments(resource)  # Reuse conservative identity validation.
    if type(lines) is not int or not 1 <= lines <= MAX_LINES:
        raise ValueError("Invalid log line limit")
    scope = ("--user", "--user-unit=" + resource.identifier) if resource.scope is Scope.USER else (
        "--system", "--unit=" + resource.identifier)
    return ("journalctl", *scope, "--boot", "--no-pager", "--quiet",
            "--output=short-iso", "--lines=" + str(lines))


def unit_logs(resource: Resource, lines: int = 50, runner=bounded_query) -> LogResult:
    argv = log_arguments(resource, lines)
    try:
        result = runner(argv)
        if result.returncode != 0 or len(result.stdout.encode("utf-8")) > MAX_OUTPUT:
            return LogResult((), False, "Query failed or output too large")
        # Never expose terminal control characters from journal messages.
        clean = tuple("".join(c if c.isprintable() or c == "\t" else "\\u%04x" % ord(c)
                              for c in line) for line in result.stdout.splitlines())
        return LogResult(clean[-lines:], True, "Visible journal entries only")
    except (OSError, subprocess.SubprocessError, UnicodeError, ValueError):
        return LogResult((), False, "Query unavailable")
