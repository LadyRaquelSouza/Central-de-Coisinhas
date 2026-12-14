"""Bracket structured UNIX_DIAG observations with selected process samples."""
from dataclasses import dataclass
from time import monotonic_ns
from .consumer_evidence import Consumer
from .process_identity import validate_pid, parse_stat, read_stat, MAX_SELECTION
from .socket_descriptors import read_descriptors, validate_sample
from .tcp_endpoints import read_namespace, parse_namespace
from .unix_diag import DiagRow
from .unix_diag_transport import collect, Dump, MAX_ROWS
from .state_evidence import MAX_AGE_NS


@dataclass(frozen=True)
class Candidate:
    identity: Consumer
    namespace: int
    descriptor: int
    row: DiagRow
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class Correlation:
    candidates: tuple[Candidate, ...]
    unavailable: tuple[int, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def inspect(selected: tuple[int, ...], stat_reader=read_stat,
            namespace_reader=read_namespace, fd_reader=read_descriptors,
            dump_reader=None, clock=monotonic_ns):
    """One dump for all selected processes; matching inode is only a hint."""
    if not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION:
        raise ValueError("Invalid selection")
    for pid in selected:
        validate_pid(pid)
    if len(set(selected)) != len(selected):
        raise ValueError("Duplicate PID")
    if dump_reader is None:
        dump_reader = lambda: collect(clock=clock)
    issues = ["diag-correlation-coverage-incomplete",
              "diag-correlation-socket-domain-unverified",
              "diag-correlation-boot-clock-unverified",
              "diag-correlation-continuity-unverified",
              "diag-correlation-not-peer-or-consumption-proof"]
    before = {}
    candidates = []

    def sample(pid):
        identity = parse_stat(pid, stat_reader(pid))
        namespace = parse_namespace(namespace_reader(pid))
        descriptors = validate_sample(fd_reader(pid))
        if identity != parse_stat(pid, stat_reader(pid)):
            raise ValueError("Identity changed")
        return identity, namespace, descriptors

    for pid in selected:
        try:
            started = clock()
            value = sample(pid)
            if type(started) is not int or started < 0:
                raise ValueError("Invalid start")
            before[pid] = (started, value)
        except (OSError, ValueError):
            issues.append("diag-correlation-sample-unavailable")
    if not before:
        return Correlation((), selected, tuple(dict.fromkeys(issues)))
    try:
        dump = dump_reader()
        if (not isinstance(dump, Dump) or dump.complete is not True
                or type(dump.namespace) is not int or not 1 <= dump.namespace < 2**64
                or type(dump.started_ns) is not int or type(dump.finished_ns) is not int
                or not 0 <= dump.started_ns <= dump.finished_ns
                or not isinstance(dump.rows, tuple) or len(dump.rows) > MAX_ROWS):
            raise ValueError("Invalid dump")
        by_inode = {}
        ambiguous = set()
        for row in dump.rows:
            if (not isinstance(row, DiagRow) or type(row.inode) is not int
                    or not 0 <= row.inode <= 0xffffffff):
                raise ValueError("Invalid row")
            if row.inode == 0:
                continue
            if row.inode in by_inode:
                ambiguous.add(row.inode)
            by_inode[row.inode] = row
    except (OSError, ValueError):
        return Correlation((), selected, tuple(dict.fromkeys(
            issues+["diag-correlation-dump-unavailable"])))
    issues.extend(dump.issues)
    available = set()
    for pid, (started, first) in before.items():
        try:
            second = sample(pid)
            finished = clock()
            if (type(finished) is not int
                    or not started <= dump.started_ns <= dump.finished_ns <= finished
                    or first != second or first[1] != dump.namespace):
                raise ValueError("Unmatched domain, interval or sample")
            available.add(pid)
            for fd, inode in first[2]:
                if inode in ambiguous:
                    issues.append("diag-correlation-ambiguous-inode")
                elif inode in by_inode:
                    candidates.append(Candidate(first[0], first[1], fd,
                                                by_inode[inode], started, finished))
        except (OSError, ValueError):
            issues.append("diag-correlation-sample-or-domain-unverified")
    now = clock()
    if type(now) is not int or now < 0:
        raise ValueError("Invalid review time")
    recent = tuple(c for c in candidates
                   if c.finished_ns <= now and now-c.started_ns <= MAX_AGE_NS)
    if len(recent) != len(candidates):
        issues.append("diag-correlation-time-unverified")
    if not recent:
        issues.append("diag-correlation-no-recent-candidates-not-absence")
    return Correlation(recent, tuple(pid for pid in selected if pid not in available),
                       tuple(dict.fromkeys(issues)))
