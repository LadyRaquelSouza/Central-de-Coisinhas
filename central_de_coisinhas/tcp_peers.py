"""Descriptive reciprocal TCP pairs; never infer service consumption direction."""
from dataclasses import dataclass
from collections import defaultdict
from .tcp_correlation import Candidate, Correlation
from .tcp_endpoints import TcpRow, Endpoint
from .consumer_evidence import Consumer
from .state_evidence import MAX_AGE_NS
from .process_identity import MAX_SELECTION
from .socket_descriptors import MAX_DESCRIPTORS

MAX_CANDIDATES = MAX_SELECTION * MAX_DESCRIPTORS * 2
MAX_PAIRS = 4096


@dataclass(frozen=True)
class PeerPair:
    left: Candidate
    right: Candidate


@dataclass(frozen=True)
class PeerReview:
    pairs: tuple[PeerPair, ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def review(report: Correlation, now_ns: int) -> PeerReview:
    """Only unique reciprocal established sockets in the same hinted domain.

    Deduplicate descriptor aliases, reject conflicting ownership candidates,
    and preserve uncertainty. Matching tuples do not prove simultaneity.
    """
    if (not isinstance(report, Correlation) or type(now_ns) is not int
            or now_ns < 0 or not isinstance(report.candidates, tuple)
            or len(report.candidates) > MAX_CANDIDATES):
        raise ValueError("Invalid peer review input")
    issues = list(report.issues)
    by_socket = defaultdict(list)
    for c in report.candidates:
        if (not isinstance(c, Candidate) or not isinstance(c.identity, Consumer)
                or not isinstance(c.row, TcpRow)
                or type(c.namespace) is not int or not 1 <= c.namespace < 2**64
                or type(c.descriptor) is not int or not 0 <= c.descriptor < 2**31
                or type(c.started_ns) is not int or type(c.finished_ns) is not int
                or not 0 <= c.started_ns <= c.finished_ns
                or type(c.row.family) is not int or c.row.family not in (4, 6)
                or type(c.row.inode) is not int or not 1 <= c.row.inode < 2**64
                or type(c.row.state) is not int or not 0 <= c.row.state <= 255):
            raise ValueError("Invalid socket candidate")
        for ep in (c.row.local, c.row.remote):
            if (not isinstance(ep, Endpoint) or not isinstance(ep.address, bytes)
                    or len(ep.address) != (4 if c.row.family == 4 else 16)
                    or type(ep.port) is not int or not 0 <= ep.port <= 65535):
                raise ValueError("Invalid endpoint")
        by_socket[(c.namespace, c.row.inode)].append(c)
    by_flow = defaultdict(list)
    for samples in by_socket.values():
        signatures = {(c.identity, c.row, c.started_ns, c.finished_ns) for c in samples}
        if len(signatures) != 1:
            issues.append("tcp-peer-socket-attribution-ambiguous")
            continue
        c = min(samples, key=lambda x: x.descriptor)
        if c.finished_ns > now_ns or now_ns-c.started_ns > MAX_AGE_NS:
            issues.append("tcp-peer-time-unverified")
            continue
        row = c.row
        if (row.state != 1 or not row.local.port or not row.remote.port
                or not any(row.local.address) or not any(row.remote.address)
                or row.local == row.remote):
            continue
        by_flow[(c.namespace, row.family, row.local, row.remote)].append(c)
    pairs = []
    for key, items in sorted(by_flow.items()):
        namespace, family, local, remote = key
        reverse = (namespace, family, remote, local)
        if reverse not in by_flow:
            continue
        other = by_flow[reverse]
        if len(items) != 1 or len(other) != 1:
            issues.append("tcp-peer-reciprocal-ambiguous")
            continue
        if key >= reverse:
            continue
        left, right = items[0], other[0]
        if left.identity.pid == right.identity.pid:
            issues.append("tcp-peer-same-pid-unresolved")
            continue
        if len(pairs) >= MAX_PAIRS:
            issues.append("tcp-peer-result-limit")
            break
        pairs.append(PeerPair(left, right))
    if not pairs:
        issues.append("tcp-peer-no-pairs-not-proof-of-absence")
    issues.extend(("tcp-peer-domain-unverified", "tcp-peer-simultaneity-unverified",
                   "tcp-peer-direction-unverified", "tcp-peer-traffic-unverified",
                   "tcp-peer-coverage-incomplete"))
    return PeerReview(tuple(pairs), tuple(dict.fromkeys(issues)))
