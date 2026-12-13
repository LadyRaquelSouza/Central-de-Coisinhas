"""TCP table observations, not process ownership or communication proof."""
from dataclasses import dataclass
import os
import re
import stat
import sys
from time import monotonic_ns
from .consumer_evidence import Consumer
from .process_identity import validate_pid, parse_stat, read_stat, MAX_SELECTION

MAX_TABLE = 512 * 1024
MAX_ROWS = 4096
FAMILIES = (4, 6)


@dataclass(frozen=True, order=True)
class Endpoint:
    address: bytes
    port: int


@dataclass(frozen=True, order=True)
class TcpRow:
    family: int
    local: Endpoint
    remote: Endpoint
    state: int
    inode: int


@dataclass(frozen=True)
class TableObservation:
    identity: Consumer
    namespace: int
    family: int
    rows: tuple[TcpRow, ...]
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class TableBatch:
    observations: tuple[TableObservation, ...]
    unavailable: tuple[tuple[int, int], ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def parse_namespace(raw):
    match = re.fullmatch(r"net:\[([0-9]{1,20})\]", raw) if isinstance(raw, str) else None
    if not match or not 1 <= int(match[1]) < 2**64:
        raise ValueError("Invalid network namespace hint")
    return int(match[1])


def endpoint(raw, family, byteorder):
    width = 8 if family == 4 else 32
    if not re.fullmatch(rb"[0-9A-Fa-f]{%d}:[0-9A-Fa-f]{4}" % width, raw):
        raise ValueError("Invalid endpoint")
    address, port = raw.split(b":")
    # Kernel renders native-endian 32-bit words for both address families.
    packed = b"".join(int(address[i:i+8], 16).to_bytes(4, byteorder)
                      for i in range(0, width, 8))
    return Endpoint(packed, int(port, 16))


def parse_table(raw: bytes, family: int, byteorder=sys.byteorder):
    if (type(family) is not int or family not in FAMILIES
            or byteorder not in ("little", "big")
            or not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_TABLE):
        raise ValueError("Invalid TCP table")
    lines = raw.splitlines()
    if not lines or lines[0].split()[:4] != [b"sl", b"local_address", b"rem_address", b"st"] and (
            lines[0].split()[:4] != [b"sl", b"local_address", b"remote_address", b"st"]):
        raise ValueError("Invalid TCP header")
    if len(lines)-1 > MAX_ROWS:
        raise ValueError("TCP row limit exceeded")
    rows = []
    for line in lines[1:]:
        fields = line.split()
        if (len(fields) < 10 or not re.fullmatch(rb"[0-9]+:", fields[0])
                or not re.fullmatch(rb"[0-9A-Fa-f]{2}", fields[3])
                or not re.fullmatch(rb"[0-9]{1,20}", fields[9])):
            raise ValueError("Malformed TCP row")
        inode = int(fields[9])
        if inode >= 2**64:
            raise ValueError("Invalid inode")
        # Zero is legitimate (e.g. TIME_WAIT); never use it to match a descriptor.
        rows.append(TcpRow(family, endpoint(fields[1], family, byteorder),
                           endpoint(fields[2], family, byteorder),
                           int(fields[3], 16), inode))
    return tuple(sorted(rows))


def read_namespace(pid):
    validate_pid(pid)
    return os.readlink("/proc/" + str(pid) + "/ns/net")


def read_table(pid, family):
    validate_pid(pid)
    if type(family) is not int or family not in FAMILIES:
        raise ValueError("Invalid family")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK
    parent = os.open("/proc/" + str(pid), flags | os.O_DIRECTORY)
    try:
        net = os.open("net", flags | os.O_DIRECTORY, dir_fd=parent)
        try:
            fd = os.open("tcp" if family == 4 else "tcp6", flags, dir_fd=net)
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise ValueError("Unexpected table type")
                with os.fdopen(fd, "rb", closefd=False) as stream:
                    raw = stream.read(MAX_TABLE+1)
                if len(raw) > MAX_TABLE:
                    raise ValueError("TCP table limit exceeded")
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
    """Observe namespace-wide tables; never attribute their rows to the PID."""
    if not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION:
        raise ValueError("Invalid selection")
    for pid in selected:
        validate_pid(pid)
    if len(set(selected)) != len(selected):
        raise ValueError("Duplicate PID")
    observations, unavailable = [], []
    issues = ["tcp-coverage-incomplete", "tcp-namespace-continuity-unverified",
              "tcp-boot-domain-unverified", "tcp-ownership-unverified",
              "tcp-peer-and-traffic-unverified", "tcp-observation-not-atomic"]
    for pid in selected:
        for family in FAMILIES:
            try:
                started = clock()
                first = parse_stat(pid, stat_reader(pid))
                namespace = parse_namespace(namespace_reader(pid))
                rows = parse_table(table_reader(pid, family), family)
                again = parse_namespace(namespace_reader(pid))
                second = parse_stat(pid, stat_reader(pid))
                finished = clock()
                if (type(started) is not int or type(finished) is not int
                        or not 0 <= started <= finished):
                    raise ValueError("Invalid interval")
                if first != second or namespace != again:
                    issues.append("tcp-identity-or-namespace-changed")
                    unavailable.append((pid, family))
                    continue
                observations.append(TableObservation(first, namespace, family,
                                                     rows, started, finished))
            except (OSError, ValueError):
                unavailable.append((pid, family))
                issues.append("tcp-table-unavailable")
    return TableBatch(tuple(observations), tuple(unavailable),
                      tuple(dict.fromkeys(issues)))
