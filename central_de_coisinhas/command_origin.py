"""Conservative Linux command origin checks, not executable authentication."""
import os
import stat

COMMANDS = ("systemctl", "journalctl", "busctl")


def command_path(name):
    """Require the fixed Arch/Garuda executable path and root-owned components."""
    if name not in COMMANDS:
        raise ValueError("Unsupported local command")
    path = "/usr/bin/" + name
    for component in ("/", "/usr", "/usr/bin", path):
        info = os.lstat(component)
        expected = stat.S_ISREG if component == path else stat.S_ISDIR
        if not expected(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise PermissionError("Untrusted command path")
        if component == path and (not info.st_mode & 0o111 or info.st_mode & 0o6000):
            raise PermissionError("Unsafe executable permissions")
    return path


def command_environment():
    """Minimal environment; do not inherit loader or bus-address overrides."""
    env = {"PATH": "/usr/bin", "LANG": "C", "LC_ALL": "C",
           "SYSTEMD_PAGER": "cat", "SYSTEMD_COLORS": "0"}
    # Derive the conventional local user runtime directory, not caller input.
    env["XDG_RUNTIME_DIR"] = "/run/user/" + str(os.getuid())
    return env


def prepare(argv):
    if not isinstance(argv, tuple) or not argv or any(
            not isinstance(value, str) or "\x00" in value for value in argv):
        raise ValueError("Invalid local command")
    return (command_path(argv[0]), *argv[1:]), command_environment()
