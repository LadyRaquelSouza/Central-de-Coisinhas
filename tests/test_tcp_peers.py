import unittest
from dataclasses import replace
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.tcp_endpoints import Endpoint, TcpRow
from central_de_coisinhas.tcp_correlation import Candidate, Correlation
from central_de_coisinhas.tcp_peers import review, MAX_CANDIDATES
from central_de_coisinhas.state_evidence import MAX_AGE_NS


class TcpPeerTests(unittest.TestCase):
    def setUp(self):
        self.now = MAX_AGE_NS * 2
        a = Endpoint(b"\x7f\x00\x00\x01", 45000)
        b = Endpoint(b"\x7f\x00\x00\x01", 8080)
        self.a = Candidate(Consumer(42, 10), 123, 3,
                           TcpRow(4, a, b, 1, 101), self.now-2, self.now-1)
        self.b = Candidate(Consumer(43, 11), 123, 4,
                           TcpRow(4, b, a, 1, 202), self.now-2, self.now-1)

    def run_review(self, *items):
        return review(Correlation(items, (), ("prior-gap",)), self.now)

    def test_reciprocal_pair(self):
        result = self.run_review(self.a, self.b)
        self.assertEqual(len(result.pairs), 1)
        pair = result.pairs[0]
        self.assertEqual({pair.left, pair.right}, {self.a, self.b})
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("tcp-peer-direction-unverified", result.issues)

    def test_different_namespace(self):
        self.assertEqual(self.run_review(self.a, replace(self.b, namespace=124)).pairs, ())

    def test_non_established(self):
        self.assertEqual(self.run_review(self.a, replace(self.b, row=replace(
            self.b.row, state=10))).pairs, ())

    def test_same_inode(self):
        result = self.run_review(self.a, replace(self.b, row=replace(self.b.row, inode=101)))
        self.assertEqual(result.pairs, ())
        self.assertIn("tcp-peer-socket-attribution-ambiguous", result.issues)

    def test_duplicate_descriptors(self):
        result = self.run_review(self.a, replace(self.a, descriptor=9), self.b)
        self.assertEqual(len(result.pairs), 1)

    def test_shared_socket(self):
        result = self.run_review(self.a, replace(self.a, identity=Consumer(44, 12)), self.b)
        self.assertEqual(result.pairs, ())
        self.assertIn("tcp-peer-socket-attribution-ambiguous", result.issues)

    def test_multiple_reciprocal_candidates(self):
        extra = replace(self.b, identity=Consumer(44, 12), row=replace(self.b.row, inode=303))
        result = self.run_review(self.a, self.b, extra)
        self.assertEqual(result.pairs, ())
        self.assertIn("tcp-peer-reciprocal-ambiguous", result.issues)

    def test_same_pid(self):
        result = self.run_review(self.a, replace(self.b, identity=self.a.identity))
        self.assertEqual(result.pairs, ())
        self.assertIn("tcp-peer-same-pid-unresolved", result.issues)

    def test_stale_and_future(self):
        for item in (replace(self.b, started_ns=0),
                     replace(self.b, finished_ns=self.now+1)):
            result = self.run_review(self.a, item)
            self.assertEqual(result.pairs, ())
            self.assertIn("tcp-peer-time-unverified", result.issues)

    def test_empty_not_absence(self):
        result = self.run_review()
        self.assertIn("tcp-peer-no-pairs-not-proof-of-absence", result.issues)
        self.assertIn("prior-gap", result.issues)

    def test_invalid_inputs(self):
        for item in (replace(self.a, namespace=True),
                     replace(self.a, row=replace(self.a.row, inode=0)),
                     replace(self.a, row=replace(self.a.row, local=Endpoint(b"x", 1)))):
            with self.assertRaises(ValueError):
                self.run_review(item)
        with self.assertRaises(ValueError):
            self.run_review(*((self.a,) * (MAX_CANDIDATES+1)))

    def test_ipv6_pair(self):
        a = Endpoint(bytes(15)+b"\x01", 45000)
        b = Endpoint(bytes(15)+b"\x01", 8080)
        result = self.run_review(
            replace(self.a, row=TcpRow(6, a, b, 1, 101)),
            replace(self.b, row=TcpRow(6, b, a, 1, 202)))
        self.assertEqual(len(result.pairs), 1)
