"""Conservative TCP descriptor candidates, not peer or ownership proof."""
from dataclasses import dataclass
from time import monotonic_ns
from .consumer_evidence import Consumer
from .process_identity import validate_pid, parse_stat, read_stat, MAX_SELECTION
from .socket_descriptors import read_descriptors, validate_sample
from .tcp_endpoints import (read_namespace, parse_namespace, read_table,
                            parse_table, TcpRow, FAMILIES)
from .state_evidence import MAX_AGE_NS


@dataclass(frozen=True)
class Candidate:
    identity: Consumer
    namespace: int
    descriptor: int
    row: TcpRow
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class Correlation:
    candidates: tuple[Candidate, ...]
    unavailable: tuple[tuple[int, int], ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def inspect(selected: tuple[int, ...], stat_reader=read_stat,
            namespace_reader=read_namespace, fd_reader=read_descriptors,
            table_reader=read_table, clock=monotonic_ns):
    """Bracket each namespace table with descriptor and identity samples.

    Process namespace is not necessarily socket namespace. Matching inode
    is only a candidate, not a verified socket handle or a peer relation.
    """
    if not isinstance(selected, tuple) or not 1 <= len(selected) <= MAX_SELECTION:
        raise ValueError("Invalid selection")
    for pid in selected:
        validate_pid(pid)
    if len(set(selected)) != len(selected):
        raise ValueError("Duplicate PID")
    candidates, unavailable = [], []
    issues = ["tcp-correlation-coverage-incomplete",
              "tcp-correlation-socket-domain-unverified",
              "tcp-correlation-boot-clock-unverified",
              "tcp-correlation-continuity-unverified",
              "tcp-correlation-not-peer-or-consumption-proof"]
    for pid in selected:
        for family in FAMILIES:
            try:
                started = clock()
                first = parse_stat(pid, stat_reader(pid))
                namespace = parse_namespace(namespace_reader(pid))
                before = validate_sample(fd_reader(pid))
                rows = parse_table(table_reader(pid, family), family)
                after = validate_sample(fd_reader(pid))
                repeated = parse_namespace(namespace_reader(pid))
                second = parse_stat(pid, stat_reader(pid))
                finished = clock()
                if (type(started) is not int or type(finished) is not int
                        or not 0 <= started <= finished):
                    raise ValueError("Invalid interval")
                if first != second or namespace != repeated or before != after:
                    issues.append("tcp-correlation-sample-changed")
                    unavailable.append((pid, family))
                    continue
                by_inode = {}
                ambiguous = set()
                for row in rows:
                    if row.inode == 0:
                        continue
                    if row.inode in by_inode:
                        ambiguous.add(row.inode)
                    by_inode[row.inode] = row
                for fd, inode in before:
                    if inode in ambiguous:
                        issues.append("tcp-correlation-ambiguous-inode")
                    elif inode in by_inode:
                        candidates.append(Candidate(first, namespace, fd,
                                                    by_inode[inode], started, finished))
            except (OSError, ValueError):
                unavailable.append((pid, family))
                issues.append("tcp-correlation-query-unavailable")
    now = clock()
    if type(now) is not int or now < 0:
        raise ValueError("Invalid review time")
    recent = tuple(c for c in candidates
                   if c.finished_ns <= now and now-c.started_ns <= MAX_AGE_NS)
    if len(recent) != len(candidates):
        issues.append("tcp-correlation-time-unverified")
    if not recent:
        issues.append("tcp-correlation-no-recent-candidates-not-absence")
    return Correlation(recent, tuple(unavailable), tuple(dict.fromkeys(issues)))
