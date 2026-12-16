import os
import unittest
from unittest.mock import patch
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.unix_endpoints import UnixBatch, UnixObservation, UnixRow
from central_de_coisinhas.unix_correlation import Candidate, Correlation
from central_de_coisinhas.validation_unix import collect
import socket


class UnixValidationTests(unittest.TestCase):
    def test_candidates_and_cleanup(self):
        pid = os.getpid()
        pair = socket.socketpair()
        expected = [(s.fileno(), os.fstat(s.fileno()).st_ino) for s in pair]
        def tables(selected):
            self.assertEqual(selected, (pid,))
            return UnixBatch((UnixObservation(Consumer(pid, 123), 42, (), 1, 2),), (), ())
        def correlation(selected):
            self.assertEqual(selected, (pid,))
            return Correlation(tuple(Candidate(Consumer(pid, 123), 42, fd,
                UnixRow(inode, 1, 3, 0), 1, 2) for fd, inode in expected), (), ())
        with patch("central_de_coisinhas.validation_unix.socket.socketpair", return_value=pair):
            result = collect(tables=tables, correlation=correlation)
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["safe_for_mutation"])
        self.assertTrue(all(s.fileno() == -1 for s in pair))

    def test_empty_candidates_not_positive(self):
        result = collect(tables=lambda _: UnixBatch((), (), ()),
                         correlation=lambda _: Correlation((), (), ()))
        self.assertTrue(result["checks"]["descriptor_scan_available"])
        self.assertFalse(result["checks"]["both_candidates_observed"])

    def test_failure_minimized(self):
        def fail(_):
            raise OSError("private error")
        result = collect(tables=fail, correlation=fail)
        self.assertFalse(result["checks"]["table_observed"])
        self.assertFalse(result["checks"]["descriptor_scan_available"])
        self.assertNotIn("private error", repr(result))
