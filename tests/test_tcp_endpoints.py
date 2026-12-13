import unittest
from central_de_coisinhas.tcp_endpoints import (
    collect, parse_table, parse_namespace, MAX_TABLE, MAX_ROWS)


HEADER = b"sl local_address rem_address st tx_queue rx_queue tr tm->when retrnsmt uid timeout inode\n"


def row(local=b"0100007F:1234", remote=b"0200007F:4321", inode=b"42"):
    return b"0: " + local + b" " + remote + b" 01 00000000:00000000 00:00000000 00000000 1000 0 " + inode + b"\n"


def record(pid, ticks=100):
    return str(pid).encode() + b" (test) S " + b" ".join(
        [b"0"] * 18 + [str(ticks).encode()])


def table(pid, family):
    return HEADER + (row() if family == 4 else row(
        b"00000000000000000000000001000000:1234",
        b"00000000000000000000000002000000:4321"))


class TcpEndpointTests(unittest.TestCase):
    def test_ipv4_little_endian(self):
        item = parse_table(HEADER+row(), 4, "little")[0]
        self.assertEqual(item.local.address, b"\x7f\x00\x00\x01")
        self.assertEqual(item.local.port, 0x1234)
        self.assertEqual(item.inode, 42)

    def test_ipv4_big_endian(self):
        item = parse_table(HEADER+row(b"7F000001:1234"), 4, "big")[0]
        self.assertEqual(item.local.address, b"\x7f\x00\x00\x01")

    def test_ipv6_word_order(self):
        item = parse_table(table(42, 6), 6, "little")[0]
        self.assertEqual(item.local.address, bytes(15)+b"\x01")

    def test_ipv6_alternative_header(self):
        self.assertEqual(parse_table(HEADER.replace(b"rem_address", b"remote_address"), 6), ())

    def test_zero_inode_retained(self):
        self.assertEqual(parse_table(HEADER+row(inode=b"0"), 4)[0].inode, 0)

    def test_malformed_or_oversized(self):
        for raw in (b"bad header", HEADER+row(inode=b"-1"),
                    HEADER+row(inode=b"18446744073709551616"),
                    HEADER+row(local=b"BAD:1234"), b"x"*(MAX_TABLE+1),
                    HEADER+row()*(MAX_ROWS+1)):
            with self.subTest(raw=raw[:50]), self.assertRaises(ValueError):
                parse_table(raw, 4)

    def test_namespace_hint(self):
        self.assertEqual(parse_namespace("net:[123]"), 123)
        for value in ("net:[0]", "pid:[123]", "net:[-1]"):
            with self.assertRaises(ValueError):
                parse_namespace(value)

    def test_collect_both_families(self):
        result = collect((42,), stat_reader=record, table_reader=table,
                         namespace_reader=lambda pid: "net:[123]", clock=lambda: 1)
        self.assertEqual(tuple(x.family for x in result.observations), (4, 6))
        self.assertEqual(result.unavailable, ())
        self.assertIn("tcp-ownership-unverified", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_namespace_change(self):
        hints = iter(("net:[1]", "net:[2]", "net:[3]", "net:[3]"))
        result = collect((42,), stat_reader=record, table_reader=table,
                         namespace_reader=lambda pid: next(hints), clock=lambda: 1)
        self.assertEqual(result.unavailable, ((42, 4),))
        self.assertEqual(result.observations[0].family, 6)
        self.assertIn("tcp-identity-or-namespace-changed", result.issues)

    def test_family_failure(self):
        def reader(pid, family):
            if family == 6:
                raise FileNotFoundError()
            return table(pid, family)
        result = collect((42,), stat_reader=record, table_reader=reader,
                         namespace_reader=lambda pid: "net:[123]", clock=lambda: 1)
        self.assertEqual(result.unavailable, ((42, 6),))
        self.assertEqual(len(result.observations), 1)

    def test_pid_reuse(self):
        ticks = iter((100, 101, 102, 103))
        result = collect((42,), stat_reader=lambda pid: record(pid, next(ticks)),
                         table_reader=table, namespace_reader=lambda pid: "net:[123]",
                         clock=lambda: 1)
        self.assertEqual(result.observations, ())
        self.assertEqual(result.unavailable, ((42, 4), (42, 6)))

    def test_invalid_selection(self):
        for selected in ((), (42, 42), (True,), tuple(range(1, 34))):
            with self.assertRaises(ValueError):
                collect(selected, stat_reader=lambda pid: self.fail("Unexpected read"))
