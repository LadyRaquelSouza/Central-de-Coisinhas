"""Explicit bounded UNIX_DIAG dump in the caller's network namespace."""
from dataclasses import dataclass
import os
import socket
from time import monotonic_ns
from .unix_diag import DiagRow, request, parse_datagram, MAX_DATAGRAM
from .tcp_endpoints import parse_namespace

NETLINK_SOCK_DIAG = 4
MAX_BYTES = 2 * 1024 * 1024
MAX_DATAGRAMS = 256
MAX_ROWS = 8192
TIMEOUT_NS = 2_000_000_000


@dataclass(frozen=True)
class Dump:
    rows: tuple[DiagRow, ...]
    namespace: int | None
    started_ns: int | None
    finished_ns: int | None
    complete: bool
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def current_namespace():
    return os.readlink("/proc/thread-self/ns/net")


def open_socket():
    return socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, NETLINK_SOCK_DIAG)


def collect(socket_factory=open_socket, namespace_reader=current_namespace,
            clock=monotonic_ns):
    """No namespace switching, privilege escalation, persistence or retry."""
    issues = ("unix-diag-coverage-unverified", "unix-diag-not-atomic",
              "unix-diag-namespace-continuity-unverified",
              "unix-diag-not-ownership-or-consumption-proof")
    started = None
    try:
        started = clock()
        if type(started) is not int or started < 0:
            raise ValueError("Invalid start")
        last = started

        def remaining():
            nonlocal last
            now = clock()
            if type(now) is not int or now < last or now-started >= TIMEOUT_NS:
                raise ValueError("Dump deadline or clock failure")
            last = now
            return (TIMEOUT_NS-(now-started))/1e9

        namespace = parse_namespace(namespace_reader())
        rows = []
        total = 0
        sequence = 1  # Fresh private socket, one request only.
        with socket_factory() as channel:
            channel.settimeout(remaining())
            channel.bind((0, 0))
            address = channel.getsockname()
            if (not isinstance(address, tuple) or len(address) != 2
                    or type(address[0]) is not int or not 1 <= address[0] <= 0xffffffff
                    or address[1] != 0):
                raise ValueError("Unexpected local netlink address")
            port = address[0]
            payload = request(sequence, port)
            channel.settimeout(remaining())
            if channel.sendto(payload, (0, 0)) != len(payload):
                raise ValueError("Incomplete request")
            for _ in range(MAX_DATAGRAMS):
                channel.settimeout(remaining())
                raw, ancillary, flags, sender = channel.recvmsg(MAX_DATAGRAM)
                remaining()
                if (sender != (0, 0) or ancillary
                        or flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC)):
                    raise ValueError("Untrusted or truncated datagram")
                total += len(raw)
                if total > MAX_BYTES:
                    raise ValueError("Dump byte limit")
                result = parse_datagram(raw, sequence, port)
                rows.extend(result.rows)
                if len(rows) > MAX_ROWS:
                    raise ValueError("Dump row limit")
                if result.done:
                    break
            else:
                raise ValueError("Dump datagram limit")
        if parse_namespace(namespace_reader()) != namespace:
            raise ValueError("Namespace changed")
        remaining()
        return Dump(tuple(rows), namespace, started, last, True, issues)
    except (OSError, ValueError, AttributeError, OverflowError):
        # Never return partial rows, addresses, or raw exception contents.
        return Dump((), None, None, None, False, issues+("unix-diag-dump-unavailable",))
