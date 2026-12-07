from datetime import datetime, timezone
import unittest
from central_de_coisinhas.core import Action, Observation, Policy, Resource, Runtime, Scope, Startup
from central_de_coisinhas.groups import Dependency
from central_de_coisinhas.registry import Registration, Registry
from central_de_coisinhas.profiles import (
    Desired, Profile, capture, restoration_profile, plan_profile, encode_document, decode_document,
)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.a = Resource("systemd", Scope.USER, "alpha.service")
        self.b = Resource("systemd", Scope.USER, "beta.service")
        self.registry = Registry(tuple(Registration(r, Policy(frozenset(Action), False)) for r in (self.a, self.b)))
        self.obs = tuple(Observation(r, Runtime.INACTIVE, Startup.DISABLED, frozenset(Action)) for r in (self.a, self.b))

    def plan(self, entries, dependencies=(), complete=True, registry=None):
        return plan_profile(Profile("example", entries), self.obs, dependencies,
                            self.registry if registry is None else registry, complete=complete)

    def test_profile_round_trip(self):
        p = Profile("example", (Desired(self.a, Runtime.ACTIVE), Desired(self.b, startup=Startup.ENABLED)))
        self.assertEqual(decode_document(encode_document(p)), p)

    def test_snapshot_round_trip(self):
        s = capture("example", self.obs, now=datetime(2026, 1, 1, tzinfo=timezone.utc))
        self.assertEqual(decode_document(encode_document(s)), s)
        self.assertEqual(restoration_profile(s).entries[0], Desired(self.a, Runtime.INACTIVE, Startup.DISABLED))

    def test_unknown_restoration_refused(self):
        s = capture("example", (Observation(self.a, Runtime.UNKNOWN, Startup.DISABLED, frozenset()),))
        with self.assertRaises(ValueError):
            restoration_profile(s)

    def test_names_and_duplicates(self):
        for name in ("../example", "", "a/b"):
            with self.assertRaises(ValueError):
                Profile(name, ())
        with self.assertRaises(ValueError):
            Profile("example", (Desired(self.a, Runtime.ACTIVE), Desired(self.a, Runtime.INACTIVE)))

    def test_invalid_desired(self):
        for state in (Runtime.FAILED, Runtime.UNKNOWN, "active"):
            with self.assertRaises(ValueError):
                Desired(self.a, state)
        with self.assertRaises(ValueError):
            Desired(self.a)
        with self.assertRaises(ValueError):
            Desired(Resource("xdg", Scope.USER, "example.desktop"), Runtime.ACTIVE)

    def test_no_change(self):
        p = self.plan((Desired(self.a, Runtime.INACTIVE),))
        self.assertTrue(p.permitted)
        self.assertEqual(p.groups, ())

    def test_dependency_order(self):
        p = self.plan((Desired(self.a, Runtime.ACTIVE), Desired(self.b, Runtime.ACTIVE)),
                      (Dependency(self.a, self.b),))
        self.assertTrue(p.permitted)
        self.assertEqual([s.resource for s in p.groups[0].steps], [self.b, self.a])

    def test_mixed_phases_blocked(self):
        p = self.plan((Desired(self.a, Runtime.ACTIVE, Startup.ENABLED),))
        self.assertFalse(p.permitted)
        self.assertEqual(p.groups, ())

    def test_incomplete_or_unregistered(self):
        self.assertFalse(self.plan((Desired(self.a, Runtime.ACTIVE),), complete=False).permitted)
        self.assertFalse(self.plan((Desired(self.a, Runtime.ACTIVE),), registry=Registry()).permitted)

    def test_protected_blocks_change(self):
        self.assertFalse(self.plan((Desired(self.a, Runtime.ACTIVE),),
                                  registry=Registry().register(self.a)).permitted)

    def test_invalid_schema(self):
        for raw in (b'{"version":true}', b'{"version":1,"version":1}',
                    b'{"version":1,"kind":"profile","name":"example","entries":[],"extra":0}'):
            with self.assertRaises(ValueError):
                decode_document(raw)

    def test_naive_timestamp(self):
        with self.assertRaises(ValueError):
            capture("example", self.obs, now=datetime(2026, 1, 1))
