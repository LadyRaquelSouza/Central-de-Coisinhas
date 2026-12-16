"""Opt-in procfs probe restricted to the current Python process."""
import json
import os
from .process_identity import collect as collect_process
from .cgroup_context import collect as collect_membership


def collect(*, process_reader=collect_process, membership_reader=collect_membership):
    pid = os.getpid()
    process = membership = None
    try:
        batch = process_reader((pid,))
        if len(batch.observations) == 1 and not batch.unavailable:
            item = batch.observations[0]
            if item.identity.pid == pid:
                process = item
    except (OSError, ValueError):
        pass
    try:
        batch = membership_reader((pid,))
        if len(batch.observations) == 1 and not batch.unavailable:
            item = batch.observations[0]
            if item.identity.pid == pid:
                membership = item
    except (OSError, ValueError):
        pass
    return {"schema": 1, "checks": {
                "process_observed": process is not None,
                "membership_observed": membership is not None,
                "identity_matches": (process is not None and membership is not None
                                     and process.identity == membership.identity)},
            "safe_for_mutation": False,
            "limitations": ["current process only", "separate observations",
                            "no namespace or unit ownership proof",
                            "no resource consumption or authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
