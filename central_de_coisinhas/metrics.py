"""On-demand Linux procfs metrics; no monitoring daemon or persistence."""
from dataclasses import dataclass
from pathlib import Path
import os
import time
import math


@dataclass(frozen=True)
class Memory:
    total: int
    available: int
    swap_total: int
    swap_free: int

    @property
    def swap_used(self):
        return self.swap_total - self.swap_free


@dataclass(frozen=True)
class Sample:
    memory: Memory
    cpu: tuple[int, ...]
    swap_in_pages: int
    swap_out_pages: int
    page_size: int
    monotonic: float
    boot_id: str


@dataclass(frozen=True)
class Comparison:
    elapsed: float
    available_change: int
    swap_used_change: int
    cpu_idle_percent: float
    cpu_iowait_percent: float
    swap_in_bytes_per_second: float
    swap_out_bytes_per_second: float


def parse_memory(raw: str) -> Memory:
    fields = {}
    wanted = {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}
    for line in raw.splitlines():
        key, sep, value = line.partition(":")
        if sep and key in wanted:
            parts = value.split()
            if key in fields or len(parts) != 2 or parts[1] != "kB":
                raise ValueError("Invalid memory field")
            fields[key] = int(parts[0]) * 1024
    if set(fields) != wanted or any(v < 0 for v in fields.values()):
        raise ValueError("Incomplete memory metrics")
    m = Memory(fields["MemTotal"], fields["MemAvailable"], fields["SwapTotal"], fields["SwapFree"])
    if not m.total or m.available > m.total or m.swap_free > m.swap_total:
        raise ValueError("Inconsistent memory metrics")
    return m


def parse_cpu(raw: str) -> tuple[int, ...]:
    rows = [line.split()[1:] for line in raw.splitlines() if line.split()[:1] == ["cpu"]]
    if len(rows) != 1 or len(rows[0]) < 8:
        raise ValueError("Missing aggregate CPU counters")
    # guest and guest_nice are already included in user and nice.
    values = tuple(int(x) for x in rows[0][:8])
    if any(x < 0 for x in values):
        raise ValueError("Invalid CPU counters")
    return values


def parse_swap(raw: str) -> tuple[int, int]:
    values = {}
    for line in raw.splitlines():
        parts = line.split()
        if parts and parts[0] in ("pswpin", "pswpout"):
            if len(parts) != 2 or parts[0] in values:
                raise ValueError("Invalid swap counter")
            values[parts[0]] = int(parts[1])
    if set(values) != {"pswpin", "pswpout"} or any(v < 0 for v in values.values()):
        raise ValueError("Missing or invalid swap counters")
    return values["pswpin"], values["pswpout"]


def sample(proc: Path = Path("/proc"), *, clock=time.monotonic, page_size=None) -> Sample:
    """Read only the required procfs files. Errors propagate to the caller."""
    boot = (proc / "sys/kernel/random/boot_id").read_text().strip()
    if not boot:
        raise ValueError("Missing boot identity")
    memory = parse_memory((proc / "meminfo").read_text())
    cpu = parse_cpu((proc / "stat").read_text())
    swap_in, swap_out = parse_swap((proc / "vmstat").read_text())
    size = os.sysconf("SC_PAGE_SIZE") if page_size is None else page_size
    now = clock()
    if type(size) is not int or size <= 0 or not math.isfinite(now):
        raise ValueError("Invalid sample metadata")
    if (proc / "sys/kernel/random/boot_id").read_text().strip() != boot:
        raise ValueError("Boot changed during sampling")
    return Sample(memory, cpu, swap_in, swap_out, size, now, boot)


def compare(before: Sample, after: Sample) -> Comparison:
    elapsed = after.monotonic - before.monotonic
    if (not math.isfinite(elapsed) or elapsed <= 0 or before.boot_id != after.boot_id
            or before.page_size != after.page_size or before.page_size <= 0
            or len(before.cpu) != 8 or len(after.cpu) != 8):
        raise ValueError("Incompatible samples")
    deltas = tuple(b - a for a, b in zip(before.cpu, after.cpu))
    incoming = after.swap_in_pages - before.swap_in_pages
    outgoing = after.swap_out_pages - before.swap_out_pages
    if min(*deltas, incoming, outgoing) < 0 or sum(deltas) <= 0:
        raise ValueError("Counters reset or interval too short")
    return Comparison(elapsed, after.memory.available - before.memory.available,
                      after.memory.swap_used - before.memory.swap_used,
                      100 * deltas[3] / sum(deltas), 100 * deltas[4] / sum(deltas),
                      incoming * before.page_size / elapsed,
                      outgoing * before.page_size / elapsed)
