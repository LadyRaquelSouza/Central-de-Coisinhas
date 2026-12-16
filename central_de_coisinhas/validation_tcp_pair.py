"""Explicit loopback-only TCP fixture; no external traffic or persistent changes."""
import json
import os
import socket
import subprocess
import sys
from time import monotonic_ns
from .tcp_correlation import inspect
from .tcp_peers import review

_CHILD = """
import socket, sys
with socket.create_connection(("127.0.0.1", int(sys.argv[1])), timeout=5) as s:
    s.settimeout(20)
    s.recv(1)
"""


def match_pair(report, now, parent, child, local, remote):
    expected = {parent, child}
    for pair in review(report, now).pairs:
        a, b = pair.left, pair.right
        if {a.identity.pid, b.identity.pid} != expected:
            continue
        own = a if a.identity.pid == parent else b
        if (own.row.family == 4
                and own.row.local.address == socket.inet_aton("127.0.0.1")
                and own.row.remote.address == socket.inet_aton("127.0.0.1")
                and own.row.local.port == local and own.row.remote.port == remote):
            return True
    return False


def collect():
    checks = {"connected": False, "scan_available": False, "pair_observed": False}
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            listener.settimeout(5)
            with subprocess.Popen([sys.executable, "-I", "-c", _CHILD,
                                   str(listener.getsockname()[1])],
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL) as child:
                try:
                    conn, peer = listener.accept()
                    with conn:
                        checks["connected"] = True
                        report = inspect((os.getpid(), child.pid))
                        checks["scan_available"] = not any(
                            family == 4 for _, family in report.unavailable)
                        checks["pair_observed"] = (checks["scan_available"]
                            and child.poll() is None
                            and match_pair(report, monotonic_ns(), os.getpid(),
                                           child.pid, conn.getsockname()[1], peer[1]))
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
            "limitations": ["temporary IPv4 loopback fixture only",
                            "separate observations; no authenticated ownership",
                            "no traffic or consumption proof",
                            "no authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
