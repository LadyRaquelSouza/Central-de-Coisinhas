"""Descriptive consumer evidence; absence of observations never proves safety."""
from dataclasses import dataclass
from enum import Enum
from .relation_graph import Graph, Node
from .relation_impact import analyze
from .core import Action
from .state_evidence import MAX_AGE_NS

MAX_EVIDENCE = 4096


class Channel(str, Enum):
    DECLARED = "declared"
    SOCKET = "socket"
    DBUS = "dbus"
    CGROUP = "cgroup"
    APPLICATION = "application"


class Coverage(str, Enum):
    NOT_INSPECTED = "not-inspected"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class Consumer:
    """Local process identity hint, not a verified process handle."""
    pid: int
    start_ticks: int

    def __post_init__(self):
        if (type(self.pid) is not int or not 1 <= self.pid <= 2**31-1
                or type(self.start_ticks) is not int
                or not 0 <= self.start_ticks < 2**64):
            raise ValueError("Invalid process identity")


@dataclass(frozen=True)
class ConsumerEvidence:
    provider: Node
    consumer: Node | Consumer
    channel: Channel
    started_ns: int
    finished_ns: int


@dataclass(frozen=True)
class ConsumerReview:
    target: Node
    evidence: tuple[ConsumerEvidence, ...]
    recent: tuple[ConsumerEvidence, ...]
    coverage: tuple[tuple[Channel, Coverage], ...]
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self) -> bool:
        return False


def review(graph: Graph, target: Node,
           evidence: tuple[ConsumerEvidence, ...],
           coverage: tuple[tuple[Channel, Coverage], ...],
           now_ns: int) -> ConsumerReview:
    """Retain positive claims even when stale or identity attribution is uncertain.

    Channels describe claimed evidence sources, not authenticated provenance.
    No channel can claim complete coverage in this model.
    """
    baseline = analyze(graph, target, Action.STOP)
    target = baseline.target
    aliases = dict(graph.aliases)
    nodes = set(graph.nodes)
    observed = set(graph.observed)
    if type(now_ns) is not int or now_ns < 0:
        raise ValueError("Invalid reference time")
    if not isinstance(evidence, tuple) or len(evidence) > MAX_EVIDENCE:
        raise ValueError("Invalid evidence batch")
    if not isinstance(coverage, tuple) or len(coverage) > len(Channel):
        raise ValueError("Invalid coverage")
    status = {}
    for pair in coverage:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("Invalid coverage entry")
        channel, value = pair
        if not isinstance(channel, Channel) or not isinstance(value, Coverage) or channel in status:
            raise ValueError("Invalid or duplicate coverage")
        status[channel] = value
    claims, recent, seen = [], [], set()
    issues = list(baseline.issues)
    for item in evidence:
        if (not isinstance(item, ConsumerEvidence)
                or not isinstance(item.provider, Node)
                or not isinstance(item.consumer, (Node, Consumer))
                or not isinstance(item.channel, Channel)
                or type(item.started_ns) is not int
                or type(item.finished_ns) is not int
                or not 0 <= item.started_ns <= item.finished_ns):
            raise ValueError("Invalid consumer evidence")
        provider = aliases.get(item.provider, item.provider)
        consumer = (aliases.get(item.consumer, item.consumer)
                    if isinstance(item.consumer, Node) else item.consumer)
        if provider != target:
            raise ValueError("Evidence outside requested provider")
        normalized = ConsumerEvidence(provider, consumer, item.channel,
                                      item.started_ns, item.finished_ns)
        if normalized in seen:
            issues.append("consumer-duplicate-evidence")
            continue
        seen.add(normalized)
        claims.append(normalized)
        valid = provider in observed
        if isinstance(consumer, Node):
            valid = valid and consumer in observed
            if consumer == provider:
                issues.append("consumer-self-attribution")
                valid = False
        else:
            issues.append("consumer-process-identity-unverified")
            valid = False
        if not valid:
            issues.append("consumer-identity-unverified")
        if status.get(item.channel) is not Coverage.PARTIAL:
            issues.append("consumer-coverage-inconsistent")
            valid = False
        if item.finished_ns > now_ns:
            issues.append("consumer-future-observation")
            valid = False
        elif now_ns - item.started_ns > MAX_AGE_NS:
            issues.append("consumer-stale-observation")
            valid = False
        if valid:
            recent.append(normalized)
    if claims:
        issues.append("consumer-positive-claims-present")
    else:
        issues.append("consumer-no-positive-claims-not-proof-of-absence")
    issues.extend(("consumer-coverage-incomplete", "consumer-source-unauthenticated",
                   "consumer-clock-domain-unverified", "consumer-atomicity-unverified"))
    return ConsumerReview(target, tuple(claims), tuple(recent),
                          tuple((c, status.get(c, Coverage.NOT_INSPECTED)) for c in Channel),
                          tuple(dict.fromkeys(issues)))
