import struct
import unittest
from central_de_coisinhas.unix_diag import request, parse_datagram, MAX_DATAGRAM, MAX_MESSAGES


def msg(kind=20, payload=b"", flags=2, seq=7, pid=9):
    return struct.pack("=IHHII", 16+len(payload), kind, flags, seq, pid)+payload


def record(attrs=b"", family=1):
    return struct.pack("=BBBBIII", family, 1, 1, 0, 42, 10, 20)+attrs


def peer(value=43):
    return struct.pack("=HHI", 8, 2, value)


DONE = msg(3, struct.pack("=i", 0))


class UnixDiagTests(unittest.TestCase):
    def test_request(self):
        raw = request(7, 9)
        self.assertEqual(struct.unpack_from("=IHHII", raw), (40, 20, 0x301, 7, 9))
        self.assertEqual(struct.unpack_from("=BBHIIIII", raw, 16),
                         (1, 0, 0, 0xffffffff, 0, 4, 0xffffffff, 0xffffffff))

    def test_peer(self):
        result = parse_datagram(msg(payload=record(peer()))+DONE, 7, 9)
        row, = result.rows
        self.assertEqual((row.inode, row.peer_inode, row.cookie), (42, 43, (10, 20)))
        self.assertTrue(result.done)
        self.assertFalse(result.safe_for_mutation)

    def test_no_peer(self):
        for attrs in (b"", peer(0)):
            result = parse_datagram(msg(payload=record(attrs)), 7, 9)
            self.assertIsNone(result.rows[0].peer_inode)
            self.assertFalse(result.done)

    def test_unknown_attribute_discarded(self):
        attr = struct.pack("=HH", 7, 0)+b"abc"+b"\0"
        self.assertEqual(parse_datagram(msg(payload=record(attr+peer())), 7, 9).rows[0].peer_inode, 43)

    def test_duplicate_peer(self):
        with self.assertRaises(ValueError):
            parse_datagram(msg(payload=record(peer()+peer())), 7, 9)

    def test_invalid_attributes(self):
        for attr in (b"x", struct.pack("=HH", 3, 2), struct.pack("=HH", 8, 2),
                     struct.pack("=HHI", 8, 0x8002, 43), struct.pack("=HH", 4, 2)):
            with self.assertRaises(ValueError):
                parse_datagram(msg(payload=record(attr)), 7, 9)

    def test_wrong_family_or_short(self):
        for payload in (record(family=2), b"short"):
            with self.assertRaises(ValueError):
                parse_datagram(msg(payload=payload), 7, 9)

    def test_mismatched_header(self):
        for raw in (msg(payload=record(), seq=8), msg(payload=record(), pid=0),
                    msg(payload=record(), flags=18), msg(payload=record())[:-1]):
            with self.assertRaises(ValueError):
                parse_datagram(raw, 7, 9)

    def test_error_and_overrun(self):
        for kind in (2, 4, 99):
            with self.assertRaises(ValueError):
                parse_datagram(msg(kind, struct.pack("=i", -1)), 7, 9)

    def test_done_validation(self):
        for raw in (msg(3, b""), msg(3, struct.pack("=i", -1)), DONE+DONE):
            with self.assertRaises(ValueError):
                parse_datagram(raw, 7, 9)
        self.assertTrue(parse_datagram(DONE, 7, 9).done)

    def test_limits(self):
        for raw in (b"", b"x"*(MAX_DATAGRAM+1), msg(payload=record())*(MAX_MESSAGES+1)):
            with self.assertRaises(ValueError):
                parse_datagram(raw, 7, 9)

    def test_invalid_request(self):
        for seq in (0, -1, True, 2**32):
            with self.assertRaises(ValueError):
                request(seq)
