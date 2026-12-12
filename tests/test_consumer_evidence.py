import unittest
from central_de_coisinhas.core import Scope
from central_de_coisinhas.relation_graph import Graph, Node
from central_de_coisinhas.consumer_evidence import (
    Consumer, ConsumerEvidence, Channel, Coverage, review)
from central_de_coisinhas.state_evidence import MAX_AGE_NS


class ConsumerEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.a = Node(Scope.SYSTEM, "provider.service")
        self.b = Node(Scope.USER, "consumer.service")
        self.alias = Node(Scope.SYSTEM, "alias.service")
        self.graph = Graph((self.a, self.b), ((self.alias, self.a),),
                           (), (self.a, self.b), ())
        self.now = MAX_AGE_NS * 2
        self.coverage = ((Channel.SOCKET, Coverage.PARTIAL),)

    def claim(self, provider=None, consumer=None, started=None, finished=None,
              channel=Channel.SOCKET):
        return ConsumerEvidence(provider or self.a, consumer or self.b, channel,
                                self.now - 1 if started is None else started,
                                self.now if finished is None else finished)

    def test_recent_cross_scope_claim(self):
        result = review(self.graph, self.a, (self.claim(),), self.coverage, self.now)
        self.assertEqual(result.recent, result.evidence)
        self.assertIn("consumer-positive-claims-present", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_empty_not_absence(self):
        result = review(self.graph, self.a, (), (), self.now)
        self.assertIn("consumer-no-positive-claims-not-proof-of-absence", result.issues)
        self.assertIn("consumer-coverage-incomplete", result.issues)
        self.assertTrue(all(v is Coverage.NOT_INSPECTED for _, v in result.coverage))
        self.assertFalse(result.safe_for_mutation)

    def test_alias_normalized(self):
        result = review(self.graph, self.alias, (self.claim(provider=self.alias),),
                        self.coverage, self.now)
        self.assertEqual(result.target, self.a)
        self.assertEqual(result.evidence[0].provider, self.a)

    def test_stale_claim_retained(self):
        result = review(self.graph, self.a,
                        (self.claim(started=self.now-MAX_AGE_NS-1),),
                        self.coverage, self.now)
        self.assertEqual(len(result.evidence), 1)
        self.assertEqual(result.recent, ())
        self.assertIn("consumer-stale-observation", result.issues)

    def test_future_claim_retained(self):
        result = review(self.graph, self.a, (self.claim(finished=self.now+1),),
                        self.coverage, self.now)
        self.assertEqual(len(result.evidence), 1)
        self.assertEqual(result.recent, ())
        self.assertIn("consumer-future-observation", result.issues)

    def test_process_hint_not_verified(self):
        result = review(self.graph, self.a, (self.claim(consumer=Consumer(42, 10)),),
                        self.coverage, self.now)
        self.assertEqual(len(result.evidence), 1)
        self.assertEqual(result.recent, ())
        self.assertIn("consumer-process-identity-unverified", result.issues)

    def test_unknown_consumer_retained(self):
        unknown = Node(Scope.USER, "unknown.service")
        result = review(self.graph, self.a, (self.claim(consumer=unknown),),
                        self.coverage, self.now)
        self.assertEqual(result.evidence[0].consumer, unknown)
        self.assertEqual(result.recent, ())
        self.assertIn("consumer-identity-unverified", result.issues)

    def test_self_attribution(self):
        result = review(self.graph, self.a, (self.claim(consumer=self.alias),),
                        self.coverage, self.now)
        self.assertEqual(result.recent, ())
        self.assertIn("consumer-self-attribution", result.issues)

    def test_duplicate_normalized(self):
        result = review(self.graph, self.a,
                        (self.claim(), self.claim(provider=self.alias)),
                        self.coverage, self.now)
        self.assertEqual(len(result.evidence), 1)
        self.assertIn("consumer-duplicate-evidence", result.issues)

    def test_coverage_inconsistency(self):
        result = review(self.graph, self.a, (self.claim(),), (), self.now)
        self.assertEqual(result.recent, ())
        self.assertIn("consumer-coverage-inconsistent", result.issues)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            Consumer(True, 10)
        with self.assertRaises(ValueError):
            review(self.graph, self.a, (self.claim(provider=self.b),),
                   self.coverage, self.now)
        with self.assertRaises(ValueError):
            review(self.graph, self.a, (), self.coverage * 2, self.now)
        with self.assertRaises(ValueError):
            review(self.graph, self.a, (self.claim(started=self.now+1),),
                   self.coverage, self.now)

    def test_declared_channel_separate(self):
        result = review(self.graph, self.a,
                        (self.claim(channel=Channel.DECLARED),),
                        ((Channel.DECLARED, Coverage.PARTIAL),), self.now)
        self.assertEqual(result.recent[0].channel, Channel.DECLARED)
        self.assertIn("consumer-source-unauthenticated", result.issues)
        self.assertFalse(result.safe_for_mutation)
