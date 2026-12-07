import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from central_de_coisinhas.metrics import parse_memory, parse_cpu, parse_swap, sample, compare

MEM = "MemTotal: 4096 kB\nMemAvailable: 1024 kB\nSwapTotal: 8192 kB\nSwapFree: 4096 kB\n"
CPU = "cpu 10 20 30 40 50 60 70 80 90 100\ncpu0 1 2 3 4 5 6 7 8\n"
SWAP = "pswpin 10\npswpout 20\n"


class MetricsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.proc = Path(temp.name)
        (self.proc / "sys/kernel/random").mkdir(parents=True)
        (self.proc / "sys/kernel/random/boot_id").write_text("synthetic-boot")
        for name, value in (("meminfo", MEM), ("stat", CPU), ("vmstat", SWAP)):
            (self.proc / name).write_text(value)

    def take(self, t):
        return sample(self.proc, clock=lambda: t, page_size=4096)

    def test_memory_units(self):
        m = parse_memory(MEM)
        self.assertEqual(m.available, 1024 * 1024)
        self.assertEqual(m.swap_used, 4096 * 1024)

    def test_no_swap(self):
        m = parse_memory(MEM.replace("8192 kB", "0 kB").replace("SwapFree: 4096", "SwapFree: 0"))
        self.assertEqual(m.swap_used, 0)

    def test_memory_invalid(self):
        for raw in (MEM.replace("MemAvailable", "Other"), MEM + "MemTotal: 1 kB\n",
                    MEM.replace("1024 kB", "9999 kB"), MEM.replace("kB", "MB")):
            with self.assertRaises(ValueError):
                parse_memory(raw)

    def test_cpu_guest_not_counted(self):
        self.assertEqual(parse_cpu(CPU), (10,20,30,40,50,60,70,80))

    def test_cpu_invalid(self):
        for raw in ("cpu0 1 2 3", "cpu 1 2", CPU + CPU):
            with self.assertRaises(ValueError):
                parse_cpu(raw)

    def test_swap_invalid(self):
        for raw in ("pswpin 10", SWAP + "pswpin 5\n", "pswpin -1\npswpout 0"):
            with self.assertRaises(ValueError):
                parse_swap(raw)

    def test_comparison(self):
        a = self.take(10)
        b = replace(a, monotonic=12, cpu=(20,20,40,120,50,60,70,80),
                    swap_in_pages=12, swap_out_pages=24,
                    memory=replace(a.memory, available=a.memory.available+4096))
        c = compare(a,b)
        self.assertEqual(c.cpu_idle_percent, 80)
        self.assertEqual(c.cpu_iowait_percent, 0)
        self.assertEqual(c.swap_in_bytes_per_second, 4096)
        self.assertEqual(c.swap_out_bytes_per_second, 8192)
        self.assertEqual(c.available_change, 4096)

    def test_occupied_swap_without_activity(self):
        a = self.take(10)
        b = replace(a, monotonic=12, cpu=(10,20,30,50,50,60,70,80))
        c = compare(a,b)
        self.assertGreater(a.memory.swap_used, 0)
        self.assertEqual(c.swap_out_bytes_per_second, 0)
        self.assertEqual(c.cpu_idle_percent, 100)

    def test_incompatible_samples(self):
        a = self.take(10)
        for b in (replace(a, monotonic=11, boot_id="other"), replace(a, monotonic=11, page_size=8192),
                  replace(a, monotonic=9), replace(a, monotonic=11), replace(a, monotonic=11, swap_out_pages=0)):
            with self.assertRaises(ValueError):
                compare(a,b)

    def test_missing_file(self):
        (self.proc / "meminfo").unlink()
        with self.assertRaises(FileNotFoundError):
            self.take(10)
