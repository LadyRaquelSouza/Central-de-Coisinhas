"""Conservative reciprocal UNIX_DIAG candidates; no consumption direction."""
from collections import defaultdict
from dataclasses import dataclass
from .consumer_evidence import Consumer
from .unix_diag import DiagRow
from .unix_diag_correlation import Candidate, Correlation
from .process_identity import MAX_SELECTION
from .socket_descriptors import MAX_DESCRIPTORS
from .state_evidence import MAX_AGE_NS

MAX_CANDIDATES = MAX_SELECTION * MAX_DESCRIPTORS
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


def u32(value):
    return type(value) is int and 0 <= value <= 0xffffffff


def review(report: Correlation, now_ns: int) -> PeerReview:
    if (not isinstance(report, Correlation) or type(now_ns) is not int
            or now_ns < 0 or not isinstance(report.candidates, tuple)
            or len(report.candidates) > MAX_CANDIDATES):
        raise ValueError("Invalid UNIX peer review")
    issues = list(report.issues)
    sockets = defaultdict(list)
    cookies = defaultdict(set)
    descriptors = defaultdict(set)
    for c in report.candidates:
        if (not isinstance(c, Candidate) or not isinstance(c.identity, Consumer)
                or not isinstance(c.row, DiagRow)
                or type(c.namespace) is not int or not 1 <= c.namespace < 2**64
                or type(c.descriptor) is not int or not 0 <= c.descriptor < 2**31
                or type(c.started_ns) is not int or type(c.finished_ns) is not int
                or not 0 <= c.started_ns <= c.finished_ns):
            raise ValueError("Invalid candidate")
        r = c.row
        if (not u32(r.inode) or not r.inode
                or not isinstance(r.cookie, tuple) or len(r.cookie) != 2
                or not all(u32(v) for v in r.cookie)
                or type(r.socket_type) is not int or not 0 <= r.socket_type <= 255
                or type(r.state) is not int or not 0 <= r.state <= 255
                or (r.peer_inode is not None and
                    (not u32(r.peer_inode) or not r.peer_inode))):
            raise ValueError("Invalid diagnostic row")
        key = (c.namespace, r.inode)
        sockets[key].append(c)
        cookies[(c.namespace, r.cookie)].add(key)
        descriptors[(c.identity, c.descriptor)].add(key)
    rejected = set()
    for mapping, issue in ((cookies, "unix-peer-cookie-ambiguous"),
                           (descriptors, "unix-peer-descriptor-ambiguous")):
        for keys in mapping.values():
            if len(keys) > 1:
                rejected.update(keys)
                issues.append(issue)
    eligible = {}
    for key, samples in sockets.items():
        if key in rejected:
            continue
        if len({(c.identity, c.row, c.started_ns, c.finished_ns)
                for c in samples}) != 1:
            issues.append("unix-peer-socket-attribution-ambiguous")
            continue
        c = min(samples, key=lambda item: item.descriptor)
        if c.finished_ns > now_ns or now_ns-c.started_ns > MAX_AGE_NS:
            issues.append("unix-peer-time-unverified")
            continue
        r = c.row
        # Restrict initial model to connected stream/seqpacket sockets.
        if (r.socket_type not in (1, 5) or r.state != 1
                or r.cookie in ((0, 0), (0xffffffff, 0xffffffff))
                or r.peer_inode is None or r.peer_inode == r.inode):
            continue
        eligible[key] = c
    pairs = []
    for key, left in sorted(eligible.items()):
        reverse = (left.namespace, left.row.peer_inode)
        right = eligible.get(reverse)
        if right is None or right.row.peer_inode != left.row.inode:
            continue
        if key >= reverse:
            continue
        if (left.row.socket_type != right.row.socket_type
                or left.identity.pid == right.identity.pid
                or max(left.started_ns, right.started_ns) >
                   min(left.finished_ns, right.finished_ns)):
            issues.append("unix-peer-pair-context-unverified")
            continue
        if len(pairs) >= MAX_PAIRS:
            issues.append("unix-peer-result-limit")
            break
        pairs.append(PeerPair(left, right))
    if not pairs:
        issues.append("unix-peer-no-pairs-not-proof-of-absence")
    issues.extend(("unix-peer-domain-unverified", "unix-peer-simultaneity-unverified",
                   "unix-peer-direction-unverified", "unix-peer-traffic-unverified",
                   "unix-peer-coverage-incomplete"))
    return PeerReview(tuple(pairs), tuple(dict.fromkeys(issues)))
