"""Private, atomic profile and snapshot persistence on Linux."""
import os
from pathlib import Path
import stat
import tempfile

from .profiles import Profile, Snapshot, decode_document, encode_document, validate_name
from .registry import MAX_BYTES, private_directory


def document_directory(environment, home: Path, kind: str) -> Path:
    if kind == "profile":
        key, fallback, folder = "XDG_CONFIG_HOME", home / ".config", "profiles"
    elif kind == "snapshot":
        key, fallback, folder = "XDG_STATE_HOME", home / ".local" / "state", "snapshots"
    else:
        raise ValueError("Invalid document kind")
    base = Path(environment.get(key) or fallback)
    if not base.is_absolute():
        base = fallback
    return base / "central-de-coisinhas" / folder


class DocumentStore:
    """Cooperating profile writers; snapshots remain create-only."""

    def __init__(self, environment, home: Path, kind: str):
        self.directory = document_directory(environment, home, kind)
        self.kind = kind
        self.expected = Profile if kind == "profile" else Snapshot

    def _path(self, name):
        validate_name(name)
        return self.directory / (name + ".json")

    def _check_directories(self, create=False):
        private_directory(self.directory.parent, create=create)
        private_directory(self.directory, create=create)

    def load(self, name):
        path = self._path(name)
        self._check_directories()
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
                raise PermissionError("Unsafe document file")
            document = decode_document(handle.read(MAX_BYTES + 1))
        if not isinstance(document, self.expected) or document.name != name:
            raise ValueError("Document identity mismatch")
        return document

    def names(self):
        """Return validated names; malformed documents are reported, not hidden."""
        try:
            self._check_directories()
        except FileNotFoundError:
            return ()
        names = []
        for path in sorted(self.directory.iterdir()):
            if path.suffix == ".json":
                self.load(path.stem)
                names.append(path.stem)
        return tuple(names)

    def save(self, document, *, replace=False, expected=None):
        if not isinstance(document, self.expected) or type(replace) is not bool:
            raise ValueError("Invalid document or replacement flag")
        if replace and self.kind == "snapshot":
            raise ValueError("Snapshots cannot be replaced")
        if expected is not None and (not replace or not isinstance(expected, Profile)
                                     or expected.name != document.name):
            raise ValueError("Invalid expected profile")
        self._check_directories(create=True)
        if self.kind == "profile":
            from .storage_lock import writer_lock
            with writer_lock(self.directory, ".documents.lock"):
                return self._save_locked(document, replace, expected)
        return self._save_locked(document, replace, expected)

    def _save_locked(self, document, replace, expected):
        path = self._path(document.name)
        raw = encode_document(document)
        if replace:
            current = self.load(document.name)
            if expected is not None and current != expected:
                raise ValueError("Profile changed; reload")
        fd, temporary = tempfile.mkstemp(prefix=".document-", dir=self.directory)
        try:
            with os.fdopen(fd, "wb") as handle:
                os.fchmod(handle.fileno(), 0o600)
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
            if replace:
                os.replace(temporary, path)
            else:
                # Atomic no-clobber publication, even if another writer wins.
                os.link(temporary, path)
                os.unlink(temporary)
            directory_fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
