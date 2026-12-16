import os
import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.process_identity import ProcessBatch, ProcessObservation
from central_de_coisinhas.cgroup_context import MembershipBatch, Membership
from central_de_coisinhas.validation_process import collect


class ProcessValidationTests(unittest.TestCase):
    def test_matching_identity_and_minimized_output(self):
        identity = Consumer(os.getpid(), 123)
        def process(selected):
            self.assertEqual(selected, (os.getpid(),))
            return ProcessBatch((ProcessObservation(identity, 1, 2),), (), ())
        def membership(selected):
            self.assertEqual(selected, (os.getpid(),))
            return MembershipBatch((Membership(identity, b"/private-path", 3, 4),), (), ())
        result = collect(process_reader=process, membership_reader=membership)
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["safe_for_mutation"])
        self.assertNotIn("private-path", repr(result))

    def test_identity_mismatch(self):
        pid = os.getpid()
        result = collect(
            process_reader=lambda selected: ProcessBatch(
                (ProcessObservation(Consumer(pid, 123), 1, 2),), (), ()),
            membership_reader=lambda selected: MembershipBatch(
                (Membership(Consumer(pid, 124), b"/", 3, 4),), (), ()))
        self.assertTrue(result["checks"]["process_observed"])
        self.assertTrue(result["checks"]["membership_observed"])
        self.assertFalse(result["checks"]["identity_matches"])

    def test_independent_failure(self):
        def fail(selected):
            raise OSError("private error")
        result = collect(process_reader=fail, membership_reader=lambda selected:
            MembershipBatch((Membership(Consumer(os.getpid(), 123), b"/", 3, 4),), (), ()))
        self.assertFalse(result["checks"]["process_observed"])
        self.assertTrue(result["checks"]["membership_observed"])
        self.assertFalse(result["checks"]["identity_matches"])
        self.assertNotIn("private error", repr(result))
