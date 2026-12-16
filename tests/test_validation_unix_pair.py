import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.unix_diag import DiagRow
from central_de_coisinhas.unix_diag_correlation import Candidate, Correlation
from central_de_coisinhas.validation_unix_pair import match_pair


class UnixPairValidationTests(unittest.TestCase):
    def report(self, peer=100, child=2):
        return Correlation((
            Candidate(Consumer(1, 10), 42, 3, DiagRow(100, 1, 1, (1, 2), 101), 1, 4),
            Candidate(Consumer(child, 20), 42, 4, DiagRow(101, 1, 1, (1, 3), peer), 2, 5),
        ), (), ())

    def test_expected_pair(self):
        self.assertTrue(match_pair(self.report(), 6, {(1, 3, 100), (2, 4, 101)}))

    def test_wrong_or_stale_pair(self):
        expected = {(1, 3, 100), (2, 4, 101)}
        self.assertFalse(match_pair(self.report(peer=102), 6, expected))
        self.assertFalse(match_pair(self.report(child=3), 6, expected))
        self.assertFalse(match_pair(self.report(), 10**15, expected))
        self.assertFalse(match_pair(self.report(), 6, {(1, 9, 100), (2, 4, 101)}))
