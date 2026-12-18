"""Explicit local input capture on Linux; no writes or trust inference."""
import os
import stat


def capture(path, limit):
    if type(limit) is not int or not 1 <= limit <= 8 * 1024 * 1024:
        raise ValueError("Invalid capture limit")
    # Precheck avoids opening known devices; descriptor check handles replacement.
    initial = os.stat(path, follow_symlinks=False)
    if not stat.S_ISREG(initial.st_mode) or initial.st_size > limit:
        raise ValueError("Not a bounded regular file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_size > limit
                or (before.st_dev, before.st_ino) != (initial.st_dev, initial.st_ino)):
            raise ValueError("File replaced or invalid")
        data = bytearray()
        while len(data) <= limit:
            chunk = os.read(fd, min(65536, limit + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
        after = os.fstat(fd)
        def version(s):
            return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns
        if (len(data) > limit or len(data) != before.st_size
                or version(before) != version(after)):
            raise ValueError("File changed or exceeded limit")
        return bytes(data)
    finally:
        os.close(fd)
