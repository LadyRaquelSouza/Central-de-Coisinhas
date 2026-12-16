"""Opt-in local preflight. No mutations, network, raw identifiers or logs."""
import json
import platform
from .command_origin import COMMANDS, command_path
from .boot_clock import sample, interval_issues


def collect(*, path_reader=command_path, boot_reader=sample):
    checks = {}
    for name in COMMANDS:
        try:
            path_reader(name)
        except (OSError, ValueError):
            checks[name] = "unavailable-or-rejected"
        else:
            checks[name] = "compatible"
    try:
        first, last = boot_reader(), boot_reader()
        issues = interval_issues(first, last, 30_000_000_000)
    except (OSError, ValueError):
        issues = ("boot-clock-unavailable",)
    return {"schema": 1, "python": platform.python_version(),
            "architecture": platform.machine(),
            "command_paths": checks, "boot_clock_issues": list(issues),
            "safe_for_mutation": False,
            "limitations": ["path checks only", "clock not authenticated",
                            "collectors not exercised"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
