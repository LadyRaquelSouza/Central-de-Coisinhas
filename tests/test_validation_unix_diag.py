import os
import socket
import unittest
from unittest.mock import patch
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.unix_diag import DiagRow
from central_de_coisinhas.unix_diag_transport import Dump
from central_de_coisinhas.unix_diag_correlation import Candidate, Correlation
from central_de_coisinhas.validation_unix_diag import collect


class UnixDiagValidationTests(unittest.TestCase):
    def test_complete_dump_and_candidates(self):
        pid = os.getpid()
        pair = socket.socketpair()
        rows = tuple(DiagRow(os.fstat(s.fileno()).st_ino, 1, 1,
                             (1, i), None) for i, s in enumerate(pair))
        dump = Dump(rows, 42, 2, 3, True, ())
        def correlation(selected, *, dump_reader):
            self.assertEqual(selected, (pid,))
            self.assertIs(dump_reader(), dump)
            return Correlation(tuple(Candidate(Consumer(pid, 123), 42,
                s.fileno(), row, 1, 4) for s, row in zip(pair, rows)), (), ())
        with patch("central_de_coisinhas.validation_unix_diag.socket.socketpair",
                   return_value=pair):
            result = collect(dump_reader=lambda: dump, correlation=correlation)
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["safe_for_mutation"])
        self.assertTrue(all(s.fileno() == -1 for s in pair))

    def test_incomplete_dump(self):
        def correlation(selected, *, dump_reader):
            dump_reader()
            return Correlation((), selected, ())
        result = collect(dump_reader=lambda: Dump((), None, None, None, False, ()),
                         correlation=correlation)
        self.assertTrue(result["checks"]["socketpair_created"])
        self.assertFalse(result["checks"]["dump_complete"])
        self.assertFalse(result["checks"]["descriptor_scan_available"])
        self.assertFalse(result["checks"]["both_candidates_observed"])

    def test_empty_complete_dump_not_positive(self):
        def correlation(selected, *, dump_reader):
            dump_reader()
            return Correlation((), (), ())
        result = collect(dump_reader=lambda: Dump((), 42, 2, 3, True, ()),
                         correlation=correlation)
        self.assertTrue(result["checks"]["dump_complete"])
        self.assertFalse(result["checks"]["both_candidates_observed"])
