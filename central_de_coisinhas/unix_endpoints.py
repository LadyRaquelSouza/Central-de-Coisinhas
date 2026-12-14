"""Bounded UNIX socket table observations, without paths or peer inference."""
from dataclasses import dataclass
import os
import re
import stat
from time import monotonic_ns
from .consumer_evidence import Consumer
from .process_identity import validate_pid, parse_stat, read_stat, MAX_SELECTION
from .tcp_endpoints import parse_namespace, read_namespace, MAX_TABLE, MAX_ROWS


@dataclass(frozen=True, order=True)
class UnixRow:
    inode: int
    socket_type: int
    state: int
    flags: int


@dataclass(frozen=True)
class UnixObservation:
    identity: Consumer
    namespace: int
    rows: tuple[UnixRow, ...]
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class UnixBatch:
    observations: tuple[UnixObservation, ...]
    unavailable: tuple[int, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def parse_table(raw: bytes):
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_TABLE:
        raise ValueError("Invalid UNIX table")
    # Split only on LF. Pathnames are deliberately discarded. Embedded LF
    # can make proc output ambiguous; reject malformed continuation records.
    lines = raw.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    if lines[0].split() != [b"Num", b"RefCount", b"Protocol", b"Flags",
                            b"Type", b"St", b"Inode", b"Path"]:
        raise ValueError("Invalid UNIX header")
    if len(lines)-1 > MAX_ROWS:
        raise ValueError("UNIX row limit exceeded")
    rows = []
    for line in lines[1:]:
        fields = line.split(None, 7)
        if (len(fields) < 7
                or not re.fullmatch(rb"[0-9A-Fa-f]{1,16}:", fields[0])
                or any(not re.fullmatch(rb"[0-9A-Fa-f]{8}", f)
                       for f in fields[1:4])
                or not re.fullmatch(rb"[0-9A-Fa-f]{4}", fields[4])
                or not re.fullmatch(rb"[0-9A-Fa-f]{2}", fields[5])
                or not re.fullmatch(rb"[0-9]{1,20}", fields[6])):
            raise ValueError("Malformed UNIX row")
        inode = int(fields[6])
        if inode >= 2**64:
            raise ValueError("Invalid inode")
        rows.append(UnixRow(inode, int(fields[4], 16),
                            int(fields[5], 16), int(fields[3], 16)))
    return tuple(sorted(rows))


def read_table(pid):
    validate_pid(pid)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
    parent = os.open("/proc/" + str(pid), flags | os.O_DIRECTORY)
    try:
        net = os.open("net", flags | os.O_DIRECTORY, dir_fd=parent)
        try:
            fd = os.open("unix", flags, dir_fd=net)
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise ValueError("Unexpected table type")
                with os.fdopen(fd, "rb", closefd=False) as stream:
                    raw = stream.read(MAX_TABLE+1)
                if len(raw) > MAX_TABLE:
                    raise ValueError("UNIX table limit exceeded")
                return raw
            finally:
                os.close(fd)
        finally:
            os.close(net)
    finally:
        os.close(parent)


def collect(selected: tuple[int, ...], stat_reader=read_stat,
            namespace_reader=read_namespace, table_reader=read_table,
            clock=monotonic_ns):
    if not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION:
        raise ValueError("Invalid selection")
    for pid in selected:
        validate_pid(pid)
    if len(set(selected)) != len(selected):
        raise ValueError("Duplicate PID")
    observations, unavailable = [], []
    issues = ["unix-coverage-incomplete", "unix-namespace-continuity-unverified",
              "unix-boot-domain-unverified", "unix-ownership-unverified",
              "unix-peer-and-traffic-unverified", "unix-observation-not-atomic",
              "unix-path-record-boundaries-unverified"]
    for pid in selected:
        try:
            started = clock()
            first = parse_stat(pid, stat_reader(pid))
            namespace = parse_namespace(namespace_reader(pid))
            rows = parse_table(table_reader(pid))
            again = parse_namespace(namespace_reader(pid))
            second = parse_stat(pid, stat_reader(pid))
            finished = clock()
            if (type(started) is not int or type(finished) is not int
                    or not 0 <= started <= finished):
                raise ValueError("Invalid interval")
            if first != second or namespace != again:
                issues.append("unix-identity-or-namespace-changed")
                unavailable.append(pid)
                continue
            observations.append(UnixObservation(first, namespace, rows,
                                                started, finished))
        except (OSError, ValueError):
            unavailable.append(pid)
            issues.append("unix-table-unavailable")
    return UnixBatch(tuple(observations), tuple(unavailable),
                     tuple(dict.fromkeys(issues)))
