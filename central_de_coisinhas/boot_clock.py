"""Local suspend-aware temporal hints; never authenticate a clock domain."""
from dataclasses import dataclass, field
import time
import uuid


@dataclass(frozen=True)
class BootSample:
    boot_id: uuid.UUID = field(repr=False)
    elapsed_ns: int

    def __post_init__(self):
        if (not isinstance(self.boot_id, uuid.UUID) or not self.boot_id.int
                or type(self.elapsed_ns) is not int or self.elapsed_ns < 0):
            raise ValueError("Invalid boot sample")


def sample():
    """Return a private in-memory hint, or None if unavailable."""
    try:
        with open("/proc/sys/kernel/random/boot_id", "rb") as handle:
            raw = handle.read(38)
        if len(raw) != 37 or raw[-1:] != b"\n":
            return None
        boot_id = uuid.UUID(raw[:-1].decode("ascii"))
        if str(boot_id).encode("ascii") != raw[:-1]:
            return None
        return BootSample(boot_id, time.clock_gettime_ns(time.CLOCK_BOOTTIME))
    except (OSError, ValueError, AttributeError):
        return None


def interval_issues(start, finish, limit_ns):
    if not isinstance(start, BootSample) or not isinstance(finish, BootSample):
        return ("boot-clock-unavailable",)
    if start.boot_id != finish.boot_id:
        return ("boot-identity-changed",)
    if finish.elapsed_ns < start.elapsed_ns:
        return ("boot-clock-regressed",)
    if finish.elapsed_ns - start.elapsed_ns >= limit_ns:
        return ("boot-clock-expired",)
    return ()
