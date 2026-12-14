"""Pure Linux UNIX_DIAG codec; no netlink transport or ownership inference."""
from dataclasses import dataclass
import struct

MAX_DATAGRAM = 512 * 1024
MAX_MESSAGES = 4096
AF_UNIX = 1
SOCK_DIAG_BY_FAMILY = 20
UNIX_DIAG_PEER = 2
NLMSG_DONE = 3
NLMSG_ERROR = 2
NLMSG_OVERRUN = 4
NLM_F_DUMP_INTR = 16
_HEADER = struct.Struct("=IHHII")
_RECORD = struct.Struct("=BBBBIII")
_ATTR = struct.Struct("=HH")


@dataclass(frozen=True)
class DiagRow:
    inode: int
    socket_type: int
    state: int
    cookie: tuple[int, int]
    peer_inode: int | None


@dataclass(frozen=True)
class Datagram:
    rows: tuple[DiagRow, ...]
    done: bool

    @property
    def safe_for_mutation(self):
        return False


def _u32(value):
    if type(value) is not int or not 0 <= value <= 0xffffffff:
        raise ValueError("Invalid u32")
    return value


def request(sequence, port_id=0):
    """Dump request for peer metadata only, in native byte order."""
    _u32(sequence)
    _u32(port_id)
    if sequence == 0:
        raise ValueError("Invalid sequence")
    payload = struct.pack("=BBHIIIII", AF_UNIX, 0, 0, 0xffffffff,
                          0, 4, 0xffffffff, 0xffffffff)
    return _HEADER.pack(_HEADER.size+len(payload), SOCK_DIAG_BY_FAMILY,
                        0x301, sequence, port_id)+payload


def _aligned(length):
    return (length+3) & ~3


def _row(payload):
    if len(payload) < _RECORD.size:
        raise ValueError("Short UNIX_DIAG record")
    family, kind, state, pad, inode, cookie1, cookie2 = _RECORD.unpack_from(payload)
    if family != AF_UNIX or pad != 0:
        raise ValueError("Unexpected UNIX_DIAG record")
    offset = _RECORD.size
    peer = None
    seen_peer = False
    while offset < len(payload):
        if len(payload)-offset < _ATTR.size:
            raise ValueError("Short attribute")
        length, kind_attr = _ATTR.unpack_from(payload, offset)
        if length < _ATTR.size or offset+_aligned(length) > len(payload):
            raise ValueError("Invalid attribute length")
        if kind_attr & 0x3fff == UNIX_DIAG_PEER:
            if seen_peer or kind_attr != UNIX_DIAG_PEER or length != 8:
                raise ValueError("Ambiguous peer attribute")
            seen_peer = True
            peer = struct.unpack_from("=I", payload, offset+4)[0] or None
        offset += _aligned(length)
    return DiagRow(inode, kind, state, (cookie1, cookie2), peer)


def parse_datagram(raw, sequence, port_id):
    """Parse one complete datagram; caller must verify sender and dump lifecycle."""
    _u32(sequence)
    _u32(port_id)
    if not sequence or not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_DATAGRAM:
        raise ValueError("Invalid datagram")
    offset = count = 0
    rows = []
    done = False
    while offset < len(raw):
        count += 1
        if done or count > MAX_MESSAGES or len(raw)-offset < _HEADER.size:
            raise ValueError("Invalid message boundary")
        length, kind, flags, seq, pid = _HEADER.unpack_from(raw, offset)
        if (length < _HEADER.size or offset+_aligned(length) > len(raw)
                or seq != sequence or pid != port_id or flags & NLM_F_DUMP_INTR):
            raise ValueError("Invalid or interrupted netlink message")
        payload = raw[offset+_HEADER.size:offset+length]
        if kind == SOCK_DIAG_BY_FAMILY:
            rows.append(_row(payload))
        elif kind == NLMSG_DONE:
            # Accept only the simple status form; extended ACKs are unsupported.
            if len(payload) != 4 or struct.unpack("=i", payload)[0] != 0:
                raise ValueError("Unsuccessful dump completion")
            done = True
        else:
            raise ValueError("Unexpected netlink message")
        offset += _aligned(length)
    return Datagram(tuple(rows), done)
