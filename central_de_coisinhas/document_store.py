"""Private, atomic profile and snapshot persistence on Linux."""
from contextlib import ExitStack
import os
from pathlib import Path

from .profiles import Profile, Snapshot, decode_document, encode_document, validate_name
from .registry import MAX_BYTES
from .private_storage import atomic_create, atomic_replace, private_dir_fd, read_private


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

    def _load_at(self, fd, name):
        entry = self._path(name).name
        document = decode_document(read_private(fd, entry, MAX_BYTES))
        if not isinstance(document, self.expected) or document.name != name:
            raise ValueError("Document identity mismatch")
        return document

    def load(self, name):
        validate_name(name)
        with private_dir_fd(self.directory, private_parent=True) as fd:
            return self._load_at(fd, name)

    def names(self):
        """Return validated names; malformed documents are reported, not hidden."""
        with ExitStack() as scope:
            try:
                fd = scope.enter_context(private_dir_fd(self.directory, private_parent=True))
            except FileNotFoundError:
                return ()
            names = []
            for entry in sorted(os.listdir(fd)):
                path = Path(entry)
                if path.suffix == ".json":
                    self._load_at(fd, path.stem)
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
        if self.kind == "profile":
            from .storage_lock import writer_lock
            with writer_lock(self.directory, ".documents.lock", private_parent=True) as fd:
                return self._save_at(fd, document, replace, expected)
        with private_dir_fd(self.directory, create=True, private_parent=True) as fd:
            return self._save_at(fd, document, replace, expected)

    def _save_at(self, fd, document, replace, expected):
        entry = self._path(document.name).name
        raw = encode_document(document)
        if replace:
            current = self._load_at(fd, document.name)
            if expected is not None and current != expected:
                raise ValueError("Profile changed; reload")
            atomic_replace(fd, entry, raw)
        else:
            atomic_create(fd, entry, raw)
