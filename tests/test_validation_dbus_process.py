import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.dbus_context import Scope
from central_de_coisinhas.dbus_processes import Candidate, Collection
from central_de_coisinhas.validation_dbus import TARGET
from central_de_coisinhas.validation_dbus_process import collect


class DbusProcessValidationTests(unittest.TestCase):
    def test_expected_candidate(self):
        def reader(scope, selected):
            self.assertEqual((scope, selected), (Scope.SESSION, (TARGET,)))
            return Collection(scope, "1"*32,
                (Candidate(TARGET, ":1.2", Consumer(1, 10), 1, 2),), (), ())
        result = collect(collector=reader, clock=lambda: 3)
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["safe_for_mutation"])
        self.assertNotIn(":1.2", repr(result))

    def test_empty_and_stale(self):
        empty = Collection(Scope.SESSION, "1"*32, (), (TARGET,), ())
        self.assertFalse(collect(collector=lambda *_: empty)["checks"]["owner_process_observed"])
        stale = Collection(Scope.SESSION, "1"*32,
            (Candidate(TARGET, ":1.2", Consumer(1, 10), 1, 2),), (), ())
        self.assertFalse(collect(collector=lambda *_: stale,
                                 clock=lambda: 10**15)["checks"]["owner_process_observed"])
