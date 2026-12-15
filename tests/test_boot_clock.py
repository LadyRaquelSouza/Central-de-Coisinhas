import unittest
from uuid import UUID
from central_de_coisinhas.boot_clock import BootSample, interval_issues


class BootClockTests(unittest.TestCase):
    def test_invalid_samples(self):
        for identity, elapsed in ((UUID(int=0), 0), ("not-uuid", 0),
                                  (UUID(int=1), True), (UUID(int=1), -1)):
            with self.assertRaises(ValueError):
                BootSample(identity, elapsed)

    def test_interval_boundary(self):
        start = BootSample(UUID(int=1), 10)
        self.assertEqual(interval_issues(start, BootSample(start.boot_id, 19), 10), ())
        self.assertEqual(interval_issues(start, BootSample(start.boot_id, 20), 10),
                         ("boot-clock-expired",))
        self.assertNotIn(str(start.boot_id), repr(start))
