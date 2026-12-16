import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.tcp_endpoints import Endpoint, TcpRow
from central_de_coisinhas.tcp_correlation import Candidate, Correlation
from central_de_coisinhas.validation_tcp_pair import match_pair


class TcpPairValidationTests(unittest.TestCase):
    def report(self, child=2, remote=4321):
        a = Endpoint(b"\x7f\x00\x00\x01", 1234)
        b = Endpoint(b"\x7f\x00\x00\x01", remote)
        return Correlation((
            Candidate(Consumer(1, 10), 42, 3, TcpRow(4, a, b, 1, 100), 1, 2),
            Candidate(Consumer(child, 20), 42, 4, TcpRow(4, b, a, 1, 101), 1, 2),
        ), (), ())

    def test_expected_pair(self):
        self.assertTrue(match_pair(self.report(), 3, 1, 2, 1234, 4321))

    def test_unrelated_or_stale_pair(self):
        self.assertFalse(match_pair(self.report(child=3), 3, 1, 2, 1234, 4321))
        self.assertFalse(match_pair(self.report(remote=4322), 3, 1, 2, 1234, 4321))
        self.assertFalse(match_pair(self.report(), 10**15, 1, 2, 1234, 4321))
