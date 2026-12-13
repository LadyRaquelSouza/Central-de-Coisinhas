"""Local socket descriptor hints; no peer or traffic attribution."""
from dataclasses import dataclass
import os
import re
from time import monotonic_ns
from .consumer_evidence import Consumer
from .process_identity import validate_pid, parse_stat, read_stat, MAX_SELECTION

MAX_DESCRIPTORS = 1024


@dataclass(frozen=True)
class SocketObservation:
    identity: Consumer
    descriptors: tuple[tuple[int, int], ...]
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class SocketBatch:
    observations: tuple[SocketObservation, ...]
    unavailable: tuple[int, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self) -> bool:
        return False


def parse_link(value: str) -> int | None:
    if not isinstance(value, str):
        raise ValueError("Invalid descriptor target")
    match = re.fullmatch(r"socket:\[([0-9]{1,20})\]", value)
    if match:
        inode = int(match.group(1))
        if not 1 <= inode < 2**64:
            raise ValueError("Invalid socket inode")
        return inode
    if value.startswith("socket:"):
        raise ValueError("Malformed socket target")
    return None


def read_descriptors(pid: int) -> tuple[tuple[int, int], ...]:
    """Enumerate a bounded explicit process fd directory; never open targets."""
    validate_pid(pid)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
    parent = os.open("/proc/" + str(pid), flags)
    try:
        directory = os.open("fd", flags, dir_fd=parent)
        try:
            found = []
            with os.scandir(directory) as entries:
                for index, entry in enumerate(entries):
                    if index >= MAX_DESCRIPTORS:
                        raise ValueError("Descriptor limit exceeded")
                    if not re.fullmatch(r"[0-9]{1,10}", entry.name):
                        raise ValueError("Unexpected descriptor name")
                    fd = int(entry.name)
                    if not 0 <= fd < 2**31:
                        raise ValueError("Invalid descriptor number")
                    inode = parse_link(os.readlink(entry.name, dir_fd=directory))
                    if inode is not None:
                        found.append((fd, inode))
            return tuple(sorted(found))
        finally:
            os.close(directory)
    finally:
        os.close(parent)


def validate_sample(sample):
    if not isinstance(sample, tuple) or len(sample) > MAX_DESCRIPTORS:
        raise ValueError("Invalid descriptor sample")
    seen = set()
    for pair in sample:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("Invalid descriptor entry")
        fd, inode = pair
        if (type(fd) is not int or not 0 <= fd < 2**31
                or type(inode) is not int or not 1 <= inode < 2**64
                or fd in seen):
            raise ValueError("Invalid or duplicate descriptor")
        seen.add(fd)
    return tuple(sorted(sample))


def collect(selected: tuple[int, ...], stat_reader=read_stat,
            fd_reader=read_descriptors, clock=monotonic_ns) -> SocketBatch:
    """Compare two samples bracketed by PID identity checks.

    Equal samples do not establish continuity or exclusive ownership.
    No network namespace, boot domain, peer or connection is inferred.
    """
    if not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION:
        raise ValueError("Invalid selection")
    for pid in selected:
        validate_pid(pid)
    if len(set(selected)) != len(selected):
        raise ValueError("Duplicate PID")
    observations, unavailable = [], []
    issues = ["socket-descriptor-coverage-incomplete", "socket-inode-domain-unverified",
              "socket-descriptor-continuity-unverified", "socket-peer-unverified",
              "socket-traffic-unverified", "socket-observation-not-atomic"]
    for pid in selected:
        try:
            started = clock()
            first = parse_stat(pid, stat_reader(pid))
            sample = validate_sample(fd_reader(pid))
            repeated = validate_sample(fd_reader(pid))
            second = parse_stat(pid, stat_reader(pid))
            finished = clock()
            if (type(started) is not int or type(finished) is not int
                    or not 0 <= started <= finished):
                raise ValueError("Invalid observation interval")
            if first != second or sample != repeated:
                unavailable.append(pid)
                issues.append("socket-descriptor-or-identity-changed")
                continue
            observations.append(SocketObservation(first, sample, started, finished))
        except (OSError, ValueError):
            unavailable.append(pid)
            issues.append("socket-descriptor-observation-unavailable")
    return SocketBatch(tuple(observations), tuple(unavailable),
                       tuple(dict.fromkeys(issues)))
