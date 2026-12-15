"""Nonblocking advisory writer locks for cooperating local processes."""
from contextlib import contextmanager
import fcntl
import os
from .private_storage import private_dir_fd, check_private_file


@contextmanager
def writer_lock(directory, name, *, private_parent=False):
    if name not in (".registry.lock", ".selection.lock", ".documents.lock"):
        raise ValueError("Unknown lock")
    with private_dir_fd(directory, create=True, private_parent=private_parent) as directory_fd:
        fd = os.open(name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW |
                     os.O_NONBLOCK | os.O_CLOEXEC, 0o600, dir_fd=directory_fd)
        try:
            info = os.fstat(fd)
            check_private_file(info)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            current = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
            check_private_file(current)
            if (current.st_dev, current.st_ino) != (info.st_dev, info.st_ino):
                raise PermissionError("Writer lock replaced")
            yield directory_fd
        finally:
            os.close(fd)
