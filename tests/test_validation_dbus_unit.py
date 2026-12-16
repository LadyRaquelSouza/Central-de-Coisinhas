import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.dbus_context import Scope
from central_de_coisinhas.dbus_processes import Candidate, Collection
from central_de_coisinhas.cgroup_context import Membership, MembershipBatch
from central_de_coisinhas.cgroup_units import UnitCgroup, UnitCgroupBatch
from central_de_coisinhas.validation_dbus_unit import matches, TARGET, BUS_NAME


class DbusUnitValidationTests(unittest.TestCase):
    def test_exact_and_mismatched_identity(self):
        identity = Consumer(1, 10)
        bus = Collection(Scope.SYSTEM, "1"*32,
            (Candidate(BUS_NAME, ":1.2", identity, 1, 2),), (), ())
        units = UnitCgroupBatch((UnitCgroup(TARGET, b"/init.scope", 1, 2),), ())
        for ticks, path, expected in ((10, b"/init.scope", True),
                                      (11, b"/init.scope", False),
                                      (10, b"/init.scope/child", False)):
            processes = MembershipBatch(
                (Membership(Consumer(1, ticks), path, 1, 2),), (), ())
            self.assertEqual(matches(bus, processes, units, 3), expected)
        self.assertFalse(matches(bus, MembershipBatch(
            (Membership(identity, b"/init.scope", 1, 2),), (), ()),
            units, 10**15))
