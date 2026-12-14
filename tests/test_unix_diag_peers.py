import unittest
from dataclasses import replace
from unittest.mock import patch
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.unix_diag import DiagRow
from central_de_coisinhas.unix_diag_correlation import Candidate, Correlation
from central_de_coisinhas.unix_diag_peers import review
from central_de_coisinhas.state_evidence import MAX_AGE_NS

LEFT = Candidate(Consumer(42, 100), 123, 3, DiagRow(10, 1, 1, (1, 2), 20), 1, 5)
RIGHT = Candidate(Consumer(43, 101), 123, 4, DiagRow(20, 1, 1, (3, 4), 10), 2, 6)


def run(*items, now=6):
    return review(Correlation(items, (), ()), now)


class UnixPeerTests(unittest.TestCase):
    def test_pair(self):
        result = run(RIGHT, LEFT)
        pair, = result.pairs
        self.assertEqual((pair.left, pair.right), (LEFT, RIGHT))
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("unix-peer-direction-unverified", result.issues)

    def test_alias(self):
        result = run(LEFT, replace(LEFT, descriptor=9), RIGHT)
        self.assertEqual(result.pairs[0].left, LEFT)

    def test_nonreciprocal(self):
        for peer in (None, 30, 20):
            self.assertEqual(run(LEFT, replace(RIGHT, row=replace(RIGHT.row, peer_inode=peer))).pairs, ())

    def test_shared_socket(self):
        result = run(LEFT, replace(LEFT, identity=Consumer(44, 102)), RIGHT)
        self.assertEqual(result.pairs, ())
        self.assertIn("unix-peer-socket-attribution-ambiguous", result.issues)

    def test_cookie_conflict(self):
        result = run(LEFT, replace(RIGHT, row=replace(RIGHT.row, cookie=LEFT.row.cookie)))
        self.assertEqual(result.pairs, ())
        self.assertIn("unix-peer-cookie-ambiguous", result.issues)

    def test_descriptor_conflict(self):
        third = replace(LEFT, row=replace(LEFT.row, inode=30, cookie=(5, 6)))
        result = run(LEFT, RIGHT, third)
        self.assertEqual(result.pairs, ())
        self.assertIn("unix-peer-descriptor-ambiguous", result.issues)

    def test_domain_and_pid(self):
        for other in (replace(RIGHT, namespace=124), replace(RIGHT, identity=LEFT.identity)):
            self.assertEqual(run(LEFT, other).pairs, ())

    def test_type_and_state(self):
        for row in (replace(RIGHT.row, socket_type=2), replace(RIGHT.row, socket_type=5),
                    replace(RIGHT.row, state=7), replace(RIGHT.row, cookie=(0, 0)),
                    replace(RIGHT.row, cookie=(0xffffffff, 0xffffffff))):
            self.assertEqual(run(LEFT, replace(RIGHT, row=row)).pairs, ())
        self.assertEqual(len(run(replace(LEFT, row=replace(LEFT.row, socket_type=5)),
                                 replace(RIGHT, row=replace(RIGHT.row, socket_type=5))).pairs), 1)

    def test_time(self):
        self.assertEqual(run(LEFT, RIGHT, now=MAX_AGE_NS+2).pairs, ())
        self.assertEqual(run(LEFT, RIGHT, now=5).pairs, ())
        self.assertEqual(run(LEFT, replace(RIGHT, started_ns=6)).pairs, ())

    def test_invalid(self):
        for candidate in (replace(LEFT, descriptor=-1),
                          replace(LEFT, row=replace(LEFT.row, inode=0)),
                          replace(LEFT, row=replace(LEFT.row, cookie=(True, 2))),
                          replace(LEFT, row=replace(LEFT.row, peer_inode=-1))):
            with self.assertRaises(ValueError):
                run(candidate, RIGHT)

    def test_limit(self):
        with patch("central_de_coisinhas.unix_diag_peers.MAX_PAIRS", 0):
            result = run(LEFT, RIGHT)
            self.assertEqual(result.pairs, ())
            self.assertIn("unix-peer-result-limit", result.issues)
        with patch("central_de_coisinhas.unix_diag_peers.MAX_CANDIDATES", 1):
            with self.assertRaises(ValueError):
                run(LEFT, RIGHT)

    def test_empty(self):
        result = run()
        self.assertEqual(result.pairs, ())
        self.assertIn("unix-peer-no-pairs-not-proof-of-absence", result.issues)
