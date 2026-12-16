import os
import unittest
from central_de_coisinhas import tcp_correlation, unix_diag_correlation
from central_de_coisinhas.cgroup_context import Membership, MembershipBatch
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.validation_communication import collect


class CommunicationValidationTests(unittest.TestCase):
    def run_fixture(self, failed=False):
        pid = os.getpid()
        return collect(
            tcp_reader=lambda p: tcp_correlation.Correlation(
                (), ((pid, 4), (pid, 6)) if failed else (), ()),
            unix_reader=lambda p: unix_diag_correlation.Correlation((), (), ()),
            membership_reader=lambda p: MembershipBatch(
                (Membership(Consumer(pid, 1), b"/fixture", 1, 2),), (), ()))

    def test_partial_and_unselected_distinct(self):
        result = self.run_fixture()
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["safe_for_mutation"])

    def test_failure_not_partial_success(self):
        result = self.run_fixture(failed=True)
        self.assertFalse(result["checks"]["tcp_available"])
        self.assertFalse(result["checks"]["coverage_preserved"])
        self.assertTrue(result["checks"]["unselected_sources_preserved"])
