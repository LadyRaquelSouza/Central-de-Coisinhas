import unittest
from central_de_coisinhas.unix_endpoints import collect, parse_table, MAX_TABLE, MAX_ROWS

HEADER = b"Num RefCount Protocol Flags Type St Inode Path\n"


def row(inode=b"42", path=b""):
    return b"0000000000000000: 00000002 00000000 00010000 0001 01 " + inode + (b" " + path if path else b"") + b"\n"


def record(pid, ticks=100):
    return str(pid).encode() + b" (test) S " + b" ".join(
        [b"0"] * 18 + [str(ticks).encode()])


def observe(selected=(42,), **kwargs):
    defaults = dict(stat_reader=record, namespace_reader=lambda pid: "net:[123]",
                    table_reader=lambda pid: HEADER+row(), clock=lambda: 1)
    defaults.update(kwargs)
    return collect(selected, **defaults)


class UnixEndpointTests(unittest.TestCase):
    def test_fields(self):
        item = parse_table(HEADER+row())[0]
        self.assertEqual((item.inode, item.socket_type, item.state, item.flags),
                         (42, 1, 1, 0x10000))

    def test_paths_discarded(self):
        expected = parse_table(HEADER+row())
        for path in (b"/tmp/private path", b"@abstract", b"/tmp/\xff"):
            self.assertEqual(parse_table(HEADER+row(path=path)), expected)

    def test_empty(self):
        self.assertEqual(parse_table(HEADER), ())

    def test_duplicates_preserved(self):
        self.assertEqual(len(parse_table(HEADER+row()+row())), 2)

    def test_invalid(self):
        for raw in (b"bad", HEADER+row(b"-1"), HEADER+row(b"18446744073709551616"),
                    HEADER+row(path=b"/tmp/a\ncontinuation"), HEADER+b"broken\n"):
            with self.assertRaises(ValueError):
                parse_table(raw)

    def test_limits(self):
        for raw in (b"x"*(MAX_TABLE+1), HEADER+row()*(MAX_ROWS+1)):
            with self.assertRaises(ValueError):
                parse_table(raw)

    def test_observation(self):
        result = observe()
        self.assertEqual(result.observations[0].namespace, 123)
        self.assertEqual(result.unavailable, ())
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("unix-path-record-boundaries-unverified", result.issues)

    def test_namespace_change(self):
        hints = iter(("net:[1]", "net:[2]"))
        result = observe(namespace_reader=lambda pid: next(hints))
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.observations, ())

    def test_pid_reuse(self):
        ticks = iter((100, 101))
        self.assertEqual(observe(stat_reader=lambda pid: record(pid, next(ticks))).unavailable, (42,))

    def test_partial_failure(self):
        def reader(pid):
            if pid == 42:
                raise PermissionError()
            return HEADER
        result = observe((42, 43), table_reader=reader)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(len(result.observations), 1)

    def test_invalid_clock(self):
        times = iter((2, 1))
        self.assertEqual(observe(clock=lambda: next(times)).unavailable, (42,))

    def test_invalid_selection(self):
        for selected in ((), (42, 42), (True,), tuple(range(1, 34))):
            with self.assertRaises(ValueError):
                observe(selected, stat_reader=lambda pid: self.fail("Unexpected read"))
