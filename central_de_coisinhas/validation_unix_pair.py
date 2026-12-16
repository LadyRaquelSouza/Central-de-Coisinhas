"""Explicit unnamed UNIX pair across two temporary process contexts."""
import json
import os
import socket
import subprocess
import sys
from time import monotonic_ns
from .unix_diag_correlation import inspect
from .unix_diag_peers import review

_CHILD = """
import socket, sys
with socket.socket(fileno=int(sys.argv[1])) as s:
    s.settimeout(20)
    s.recv(1)
"""


def match_pair(report, now, expected):
    return any({(c.identity.pid, c.descriptor, c.row.inode)
                for c in (pair.left, pair.right)} == expected
               for pair in review(report, now).pairs)


def collect():
    checks = {"socketpair_created": False, "child_started": False,
              "scan_available": False, "pair_observed": False}
    try:
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
        with left, right:
            checks["socketpair_created"] = True
            fd = right.fileno()
            inode = os.fstat(fd).st_ino
            with subprocess.Popen([sys.executable, "-I", "-c", _CHILD, str(fd)],
                                  pass_fds=(fd,), stdin=subprocess.DEVNULL,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as child:
                try:
                    right.close()
                    checks["child_started"] = child.poll() is None
                    expected = {(os.getpid(), left.fileno(), os.fstat(left.fileno()).st_ino),
                                (child.pid, fd, inode)}
                    report = inspect((os.getpid(), child.pid))
                    checks["scan_available"] = not report.unavailable
                    checks["pair_observed"] = (checks["scan_available"]
                        and child.poll() is None
                        and match_pair(report, monotonic_ns(), expected))
                finally:
                    if child.poll() is None:
                        child.terminate()
                    try:
                        child.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait(timeout=2)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["temporary unnamed UNIX pair across own processes",
                            "bounded kernel dump; separate observations",
                            "no authenticated ownership, traffic or consumption proof",
                            "no authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
