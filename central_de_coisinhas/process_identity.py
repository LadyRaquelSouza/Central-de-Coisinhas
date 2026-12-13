"""Local procfs identity hints, never process handles or proof of consumption."""
from dataclasses import dataclass
import os
import re
import stat
from time import monotonic_ns
from .consumer_evidence import Consumer

MAX_STAT = 8192
MAX_SELECTION = 32


@dataclass(frozen=True)
class ProcessObservation:
    identity: Consumer
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class ProcessBatch:
    observations: tuple[ProcessObservation, ...]
    unavailable: tuple[int, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self) -> bool:
        return False


def validate_pid(pid):
    if type(pid) is not int or not 1 <= pid <= 2**31-1:
        raise ValueError("Invalid PID")


def parse_stat(pid: int, raw: bytes) -> Consumer:
    """Parse field 22 without treating spaces or parentheses in comm as fields."""
    validate_pid(pid)
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_STAT:
        raise ValueError("Invalid stat record")
    prefix = str(pid).encode("ascii") + b" ("
    end = raw.rfind(b")")
    if not raw.startswith(prefix) or end < len(prefix) or raw[end+1:end+2] != b" ":
        raise ValueError("Unexpected process identity")
    fields = raw[end+2:].split()
    if (len(fields) < 20 or not re.fullmatch(rb"[A-Za-z]", fields[0])
            or any(not re.fullmatch(rb"-?[0-9]+", f) for f in fields[1:])
            or not re.fullmatch(rb"[0-9]{1,20}", fields[19])):
        raise ValueError("Invalid stat fields")
    # Reject dead/zombie observations as candidates for live attribution.
    if fields[0] in (b"Z", b"X", b"x"):
        raise ValueError("Process not live")
    return Consumer(pid, int(fields[19]))


def read_stat(pid: int) -> bytes:
    """Read a fixed procfs file without following final symlinks or FIFOs."""
    validate_pid(pid)
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    directory = os.open("/proc/" + str(pid), flags | os.O_DIRECTORY)
    try:
        fd = os.open("stat", flags, dir_fd=directory)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("Unexpected proc file type")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                raw = stream.read(MAX_STAT + 1)
            if len(raw) > MAX_STAT:
                raise ValueError("Stat limit exceeded")
            return raw
        finally:
            os.close(fd)
    finally:
        os.close(directory)


def collect(selected: tuple[int, ...], reader=read_stat,
            clock=monotonic_ns) -> ProcessBatch:
    """Read only explicit PIDs twice; matching samples are identity hints.

    PID/start ticks may still collide or be interpreted in different boot
    or namespace domains. No claim of continued liveness or atomicity.
    """
    if not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION:
        raise ValueError("Invalid selection size")
    for pid in selected:
        validate_pid(pid)
    if len(set(selected)) != len(selected):
        raise ValueError("Duplicate PID")
    observations, unavailable = [], []
    issues = ["process-selection-partial", "process-boot-namespace-unverified",
              "process-identity-not-handle", "process-continuity-unverified"]
    for pid in selected:
        try:
            started = clock()
            first = parse_stat(pid, reader(pid))
            second = parse_stat(pid, reader(pid))
            finished = clock()
            if (type(started) is not int or type(finished) is not int
                    or not 0 <= started <= finished):
                raise ValueError("Invalid clock interval")
            if first != second:
                issues.append("process-identity-changed")
                unavailable.append(pid)
                continue
            observations.append(ProcessObservation(first, started, finished))
        except (OSError, ValueError):
            unavailable.append(pid)
            issues.append("process-observation-unavailable")
    return ProcessBatch(tuple(observations), tuple(unavailable),
                        tuple(dict.fromkeys(issues)))
