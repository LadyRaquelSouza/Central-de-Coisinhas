import unittest
from uuid import UUID
from central_de_coisinhas.boot_clock import BootSample
from central_de_coisinhas.validation_preflight import collect


class PreflightTests(unittest.TestCase):
    def test_minimal_report(self):
        sample = BootSample(UUID(int=42), 1)
        report = collect(path_reader=lambda name: "/private/path",
                         boot_reader=lambda: sample)
        self.assertFalse(report["safe_for_mutation"])
        self.assertEqual(report["boot_clock_issues"], [])
        self.assertEqual(set(report["command_paths"].values()), {"compatible"})
        self.assertNotIn(str(sample.boot_id), repr(report))
        self.assertNotIn("/private/path", repr(report))

    def test_independent_failures(self):
        def path(name):
            if name == "busctl":
                raise PermissionError("private detail")
        report = collect(path_reader=path, boot_reader=lambda: None)
        self.assertEqual(report["command_paths"]["busctl"], "unavailable-or-rejected")
        self.assertEqual(report["command_paths"]["systemctl"], "compatible")
        self.assertEqual(report["boot_clock_issues"], ["boot-clock-unavailable"])
        self.assertNotIn("private detail", repr(report))
