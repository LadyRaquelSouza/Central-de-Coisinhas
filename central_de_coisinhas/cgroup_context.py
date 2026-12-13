"""Local cgroup membership context, not unit ownership or consumer proof."""
from dataclasses import dataclass
import os
import stat
from time import monotonic_ns
from .consumer_evidence import Consumer
from .process_identity import validate_pid, parse_stat, read_stat, MAX_SELECTION

MAX_CGROUP = 16384


@dataclass(frozen=True)
class Membership:
    identity: Consumer
    path: bytes
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class MembershipBatch:
    observations: tuple[Membership, ...]
    unavailable: tuple[int, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self) -> bool:
        return False


def parse_membership(raw: bytes) -> bytes:
    """Accept only a single unified hierarchy entry; do not resolve paths."""
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_CGROUP:
        raise ValueError("Invalid cgroup record")
    rows = raw.rstrip(b"\n").split(b"\n")
    if len(rows) != 1 or not rows[0].startswith(b"0::"):
        raise ValueError("Unsupported or ambiguous cgroup hierarchy")
    path = rows[0][3:]
    if (not path.startswith(b"/") or any(c < 32 or c == 127 for c in path)
            or (path != b"/" and any(part in (b"", b".", b"..")
                                      for part in path[1:].split(b"/")))
            or path.endswith(b" (deleted)")):
        raise ValueError("Invalid or ambiguous cgroup path")
    return path


def read_membership(pid: int) -> bytes:
    validate_pid(pid)
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    directory = os.open("/proc/" + str(pid), flags | os.O_DIRECTORY)
    try:
        fd = os.open("cgroup", flags, dir_fd=directory)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise ValueError("Unexpected proc file type")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                raw = stream.read(MAX_CGROUP + 1)
            if len(raw) > MAX_CGROUP:
                raise ValueError("Cgroup limit exceeded")
            return raw
        finally:
            os.close(fd)
    finally:
        os.close(directory)


def collect(selected: tuple[int, ...], stat_reader=read_stat,
            cgroup_reader=read_membership, clock=monotonic_ns) -> MembershipBatch:
    """Bracket two membership reads with process identity observations."""
    if not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION:
        raise ValueError("Invalid selection size")
    for pid in selected:
        validate_pid(pid)
    if len(set(selected)) != len(selected):
        raise ValueError("Duplicate PID")
    observations, unavailable = [], []
    issues = ["cgroup-selection-partial", "cgroup-namespace-unverified",
              "cgroup-unit-ownership-unverified", "cgroup-consumption-unverified",
              "cgroup-observation-not-atomic"]
    for pid in selected:
        try:
            started = clock()
            first = parse_stat(pid, stat_reader(pid))
            path = parse_membership(cgroup_reader(pid))
            repeated = parse_membership(cgroup_reader(pid))
            second = parse_stat(pid, stat_reader(pid))
            finished = clock()
            if (type(started) is not int or type(finished) is not int
                    or not 0 <= started <= finished):
                raise ValueError("Invalid clock interval")
            if first != second or path != repeated:
                issues.append("cgroup-identity-or-membership-changed")
                unavailable.append(pid)
                continue
            observations.append(Membership(first, path, started, finished))
        except (OSError, ValueError):
            unavailable.append(pid)
            issues.append("cgroup-observation-unavailable")
    return MembershipBatch(tuple(observations), tuple(unavailable),
                           tuple(dict.fromkeys(issues)))
