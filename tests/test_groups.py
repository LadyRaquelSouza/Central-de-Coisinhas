import unittest
from central_de_coisinhas.core import Action, Observation, Policy, Resource, Runtime, Scope, Startup
from central_de_coisinhas.groups import Dependency, plan_group
from central_de_coisinhas.registry import Registration, Registry


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = (Resource("systemd", Scope.USER, f"{x}.service") for x in ("alpha", "beta", "common"))
        self.registry = Registry(tuple(Registration(r, Policy(frozenset(Action), False))
                                       for r in (self.a, self.b, self.c)))
        self.edges = (Dependency(self.a, self.c), Dependency(self.b, self.c, "system"))

    def obs(self, **states):
        return tuple(Observation(r, states.get(r.identifier.split(".")[0], Runtime.INACTIVE),
                                 Startup.DISABLED, frozenset(Action)) for r in (self.a, self.b, self.c))

    def plan(self, targets, action, observations=None, edges=None, registry=None, complete=True):
        return plan_group(targets, action, self.obs() if observations is None else observations,
                          self.edges if edges is None else edges,
                          self.registry if registry is None else registry, complete=complete)

    def test_start_dependency_first(self):
        p = self.plan((self.a, self.c), Action.START)
        self.assertTrue(p.permitted)
        self.assertEqual([s.resource for s in p.steps], [self.c, self.a])

    def test_stop_dependents_first(self):
        p = self.plan((self.c, self.a, self.b), Action.STOP,
                      self.obs(alpha=Runtime.ACTIVE, beta=Runtime.ACTIVE, common=Runtime.ACTIVE))
        self.assertTrue(p.permitted)
        self.assertEqual(p.steps[-1].resource, self.c)

    def test_shared_dependency_preserved(self):
        p = self.plan((self.a, self.c), Action.STOP,
                      self.obs(alpha=Runtime.ACTIVE, beta=Runtime.ACTIVE, common=Runtime.ACTIVE))
        self.assertFalse(p.permitted)
        self.assertEqual(p.steps, ())

    def test_stop_only_selected_app(self):
        p = self.plan((self.a,), Action.STOP,
                      self.obs(alpha=Runtime.ACTIVE, beta=Runtime.ACTIVE, common=Runtime.ACTIVE))
        self.assertTrue(p.permitted)
        self.assertEqual([s.resource for s in p.steps], [self.a])

    def test_no_implicit_start(self):
        self.assertFalse(self.plan((self.a,), Action.START).permitted)
        self.assertTrue(self.plan((self.a,), Action.START, self.obs(common=Runtime.ACTIVE)).permitted)

    def test_incomplete_and_missing_observation(self):
        self.assertFalse(self.plan((self.a,), Action.START, complete=False).permitted)
        self.assertFalse(self.plan((self.a,), Action.START, self.obs()[:2]).permitted)

    def test_unknown_dependent_blocks_stop(self):
        self.assertFalse(self.plan((self.c,), Action.STOP,
                         self.obs(beta=Runtime.UNKNOWN, common=Runtime.ACTIVE)).permitted)

    def test_cycle(self):
        edges = (Dependency(self.a, self.c), Dependency(self.c, self.a))
        self.assertFalse(self.plan((self.a, self.c), Action.START, edges=edges).permitted)

    def test_unregistered_and_protected(self):
        self.assertFalse(self.plan((self.a, self.c), Action.START, registry=Registry()).permitted)

    def test_transitive_reverse_impact(self):
        edges = (Dependency(self.a, self.b), Dependency(self.b, self.c))
        self.assertFalse(self.plan((self.c,), Action.STOP,
                         self.obs(alpha=Runtime.ACTIVE, common=Runtime.ACTIVE), edges=edges).permitted)

    def test_restart_and_startup_separate(self):
        self.assertFalse(self.plan((self.a,), Action.RESTART).permitted)
        self.assertFalse(self.plan((self.a,), Action.ENABLE).permitted)
        self.assertTrue(self.plan((self.a,), Action.ENABLE, edges=()).permitted)

    def test_duplicate_inputs(self):
        with self.assertRaises(ValueError):
            self.plan((self.a, self.a), Action.START)
        with self.assertRaises(ValueError):
            self.plan((self.a,), Action.START, self.obs() + self.obs())

    def test_deterministic_order(self):
        one = self.plan((self.a, self.b, self.c), Action.START)
        two = self.plan((self.c, self.b, self.a), Action.START, edges=self.edges[::-1])
        self.assertEqual(one, two)
