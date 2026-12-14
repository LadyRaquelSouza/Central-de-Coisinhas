import socket
import struct
import unittest
from unittest.mock import patch
from central_de_coisinhas.unix_diag_transport import collect, TIMEOUT_NS


def msg(kind=20, payload=b"", flags=2, seq=1, pid=9):
    return struct.pack("=IHHII", 16+len(payload), kind, flags, seq, pid)+payload


ROW = msg(payload=struct.pack("=BBBBIII", 1, 1, 1, 0, 42, 10, 20))
DONE = msg(3, struct.pack("=i", 0))


class FakeSocket:
    def __init__(self, packets):
        self.packets = iter(packets)
        self.closed = False
        self.sent = []
        self.timeouts = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.closed = True

    def settimeout(self, value):
        self.timeouts.append(value)

    def bind(self, address):
        self.bound = address

    def getsockname(self):
        return (9, 0)

    def sendto(self, payload, address):
        self.sent.append((payload, address))
        return len(payload)

    def recvmsg(self, size):
        item = next(self.packets, TimeoutError())
        if isinstance(item, Exception):
            raise item
        return item if isinstance(item, tuple) else (item, [], 0, (0, 0))


class UnixDiagTransportTests(unittest.TestCase):
    def run_dump(self, packets, **kwargs):
        channel = FakeSocket(packets)
        options = dict(socket_factory=lambda: channel,
                       namespace_reader=lambda: "net:[123]", clock=lambda: 1)
        options.update(kwargs)
        result = collect(**options)
        self.assertTrue(channel.closed)
        return result, channel

    def assert_unavailable(self, result):
        self.assertFalse(result.complete)
        self.assertEqual(result.rows, ())
        self.assertIsNone(result.namespace)
        self.assertFalse(result.safe_for_mutation)

    def test_complete(self):
        result, channel = self.run_dump([ROW, DONE])
        self.assertTrue(result.complete)
        self.assertEqual(result.rows[0].inode, 42)
        self.assertEqual(result.namespace, 123)
        self.assertEqual(channel.bound, (0, 0))
        self.assertEqual(len(channel.sent), 1)
        self.assertEqual(channel.sent[0][1], (0, 0))
        self.assertFalse(result.safe_for_mutation)

    def test_empty(self):
        result, _ = self.run_dump([DONE])
        self.assertTrue(result.complete)
        self.assertEqual(result.rows, ())
        self.assertIn("unix-diag-coverage-unverified", result.issues)

    def test_sender(self):
        result, _ = self.run_dump([ROW, (DONE, [], 0, (123, 0))])
        self.assert_unavailable(result)

    def test_truncation(self):
        for flags in (socket.MSG_TRUNC, socket.MSG_CTRUNC):
            result, _ = self.run_dump([ROW, (DONE, [], flags, (0, 0))])
            self.assert_unavailable(result)

    def test_ancillary(self):
        result, _ = self.run_dump([ROW, (DONE, [(1, 2, b"x")], 0, (0, 0))])
        self.assert_unavailable(result)

    def test_incomplete(self):
        result, _ = self.run_dump([ROW])
        self.assert_unavailable(result)

    def test_interrupted(self):
        result, _ = self.run_dump([ROW, msg(3, struct.pack("=i", 0), flags=18)])
        self.assert_unavailable(result)

    def test_namespace_change(self):
        hints = iter(("net:[1]", "net:[2]"))
        result, _ = self.run_dump([ROW, DONE], namespace_reader=lambda: next(hints))
        self.assert_unavailable(result)

    def test_deadline(self):
        ticks = iter((0, 1, 2, 3, TIMEOUT_NS))
        result, _ = self.run_dump([ROW, DONE], clock=lambda: next(ticks))
        self.assert_unavailable(result)

    def test_clock_regression(self):
        ticks = iter((10, 11, 9))
        result, _ = self.run_dump([DONE], clock=lambda: next(ticks))
        self.assert_unavailable(result)

    def test_limits(self):
        for name, limit, packets in (("MAX_BYTES", len(ROW), [ROW, DONE]),
                                      ("MAX_ROWS", 1, [ROW, ROW, DONE]),
                                      ("MAX_DATAGRAMS", 1, [ROW, DONE])):
            with patch("central_de_coisinhas.unix_diag_transport."+name, limit):
                result, _ = self.run_dump(packets)
                self.assert_unavailable(result)

    def test_open_failure(self):
        def denied():
            raise PermissionError()
        self.assert_unavailable(collect(socket_factory=denied,
            namespace_reader=lambda: "net:[123]", clock=lambda: 1))
