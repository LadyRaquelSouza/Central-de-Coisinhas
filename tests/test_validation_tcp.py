import os
import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.tcp_endpoints import TableBatch, TableObservation
from central_de_coisinhas.tcp_correlation import Correlation
from central_de_coisinhas.validation_tcp import collect


class TcpValidationTests(unittest.TestCase):
    def test_empty_tables_are_available_not_peer_proof(self):
        pid = os.getpid()
        def tables(selected):
            self.assertEqual(selected, (pid,))
            return TableBatch(tuple(TableObservation(Consumer(pid, 123),
                42, family, (), 1, 2) for family in (4, 6)), (), ())
        def correlation(selected):
            self.assertEqual(selected, (pid,))
            return Correlation((), (), ())
        result = collect(tables=tables, correlation=correlation)
        self.assertTrue(all(all(c.values()) for c in result["checks"].values()))
        self.assertFalse(result["safe_for_mutation"])
        self.assertNotIn("namespace", result["checks"]["4"])

    def test_partial_failure(self):
        pid = os.getpid()
        result = collect(tables=lambda selected: TableBatch(
            (TableObservation(Consumer(pid, 123), 42, 4, (), 1, 2),),
            ((pid, 6),), ()), correlation=lambda selected:
            Correlation((), ((pid, 6),), ()))
        self.assertTrue(all(result["checks"]["4"].values()))
        self.assertFalse(any(result["checks"]["6"].values()))

    def test_errors_minimized(self):
        def fail(selected):
            raise OSError("private error")
        result = collect(tables=fail, correlation=fail)
        self.assertFalse(any(any(c.values()) for c in result["checks"].values()))
        self.assertNotIn("private error", repr(result))
