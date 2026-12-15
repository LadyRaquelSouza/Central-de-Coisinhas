"""Nonblocking advisory writer locks for cooperating local processes."""
from contextlib import contextmanager
import fcntl
import os
import stat


@contextmanager
def writer_lock(directory, name):
    if name not in (".registry.lock", ".selection.lock", ".documents.lock"):
        raise ValueError("Unknown lock")
    from .registry import private_directory
    private_directory(directory, create=True)
    fd = os.open(directory / name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW |
                 os.O_NONBLOCK | os.O_CLOEXEC, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
            raise PermissionError("Unsafe writer lock")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        current = (directory / name).lstat()
        if (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino):
            raise PermissionError("Writer lock replaced")
        yield
    finally:
        os.close(fd)
