"""Descriptor-relative private storage primitives for Linux."""
from contextlib import contextmanager
import os
import stat
import secrets


def _name(name):
    if not isinstance(name, str) or not name or name in (".", "..") or "/" in name or "\x00" in name:
        raise ValueError("Invalid storage component")
    return name


def _ancestor(info):
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid not in (0, os.getuid())
            or (info.st_mode & 0o022 and not
                (info.st_uid == 0 and info.st_mode & stat.S_ISVTX))):
        raise PermissionError("Unsafe storage ancestor")


def _private_directory(info):
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise PermissionError("Storage directory must be private")


@contextmanager
def private_dir_fd(path, *, create=False, private_parent=False):
    """Open each component without following symlinks; pin the final directory."""
    if not path.is_absolute() or path.anchor != "/" or ".." in path.parts or len(path.parts) < 2:
        raise ValueError("Unsafe storage path")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open("/", flags)
    try:
        _ancestor(os.fstat(fd))
        for index, part in enumerate(path.parts[1:], 1):
            if private_parent and index == len(path.parts) - 1:
                _private_directory(os.fstat(fd))
            _name(part)
            try:
                child = os.open(part, flags, dir_fd=fd)
            except FileNotFoundError:
                if not create:
                    raise
                try:
                    os.mkdir(part, mode=0o700, dir_fd=fd)
                except FileExistsError:
                    pass
                child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
            _ancestor(os.fstat(fd))
        _private_directory(os.fstat(fd))
        yield fd
    finally:
        os.close(fd)


def check_private_file(info):
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
        raise PermissionError("Unsafe private file")


def read_private(fd, name, limit):
    file_fd = os.open(_name(name), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK |
                      os.O_CLOEXEC, dir_fd=fd)
    with os.fdopen(file_fd, "rb") as handle:
        check_private_file(os.fstat(handle.fileno()))
        return handle.read(limit + 1)


@contextmanager
def _written_temp(fd, raw):
    temporary = ".storage-" + secrets.token_hex(16)
    file_fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                      os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd)
    try:
        with os.fdopen(file_fd, "wb") as handle:
            os.fchmod(handle.fileno(), 0o600)
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        yield temporary
    finally:
        try:
            os.unlink(temporary, dir_fd=fd)
        except FileNotFoundError:
            pass

def atomic_replace(fd, name, raw):
    """Replace one entry in the pinned directory; caller holds writer lock."""
    _name(name)
    with _written_temp(fd, raw) as temporary:
        os.replace(temporary, name, src_dir_fd=fd, dst_dir_fd=fd)
        os.fsync(fd)


def atomic_create(fd, name, raw):
    """Publish a complete file only if the destination is absent."""
    _name(name)
    with _written_temp(fd, raw) as temporary:
        os.link(temporary, name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
        os.unlink(temporary, dir_fd=fd)
        os.fsync(fd)
