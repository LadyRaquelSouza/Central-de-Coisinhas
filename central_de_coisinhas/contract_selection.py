"""Persistent descriptive selection journal; not an operational trust root."""
from dataclasses import dataclass
from datetime import date
import json
from .contract_bundle import BundleReview
from .contract_trust import Artifact
from .contracts import fields, review_date
from .registry import registry_path, unique_object
from .private_storage import atomic_replace, private_dir_fd, read_private
from .bundle_store import BundleStore

REQUIRED = ("garuda", "garuda-kde", "garuda-dr460nized")
MAX_EVENTS = 512
MAX_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class Selection:
    records: tuple[BundleReview, ...]

    def __post_init__(self):
        if (not isinstance(self.records, tuple)
                or any(not isinstance(r, BundleReview) for r in self.records)
                or tuple(r.artifact.contract_id for r in self.records) != REQUIRED):
            raise ValueError("Exact required layers in order expected")

    @property
    def safe_for_mutation(self):
        return False


def advance(history, selection):
    if not isinstance(history, tuple) or len(history) > MAX_EVENTS or not isinstance(selection, Selection):
        raise ValueError("Invalid selection history")
    previous = None
    for event in (*history, selection):
        if not isinstance(event, Selection):
            raise ValueError("Invalid selection event")
        if previous is not None:
            for old, new in zip(previous.records, event.records):
                if new.artifact.revision < old.artifact.revision:
                    raise ValueError("Contract revision regression")
                if new.artifact.revision == old.artifact.revision and new != old:
                    raise ValueError("Same revision binding changed")
        previous = event
    if history and history[-1] == selection:
        return history
    if len(history) >= MAX_EVENTS:
        raise ValueError("Selection history full")
    return (*history, selection)


def encode(history):
    data = []
    checked = ()
    for event in history:
        checked = advance(checked, event)
        data.append([{"contract_id": r.artifact.contract_id, "revision": r.artifact.revision,
                      "schema_version": r.artifact.schema_version, "sha256": r.artifact.sha256,
                      "manifest_sha256": r.manifest_sha256, "signature_sha256": r.signature_sha256,
                      "key_sha256": r.key_sha256, "signer_id": r.signer_id,
                      "reviewed_on": r.reviewed_on.isoformat()} for r in event.records])
    if checked != history:
        raise ValueError("Duplicate selection event")
    raw = json.dumps({"version": 1, "events": data}, sort_keys=True,
                     separators=(",", ":")).encode("ascii")
    if len(raw) > MAX_BYTES:
        raise ValueError("Selection history too large")
    return raw


def decode(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ValueError("Invalid history size")
    try:
        data = json.loads(raw.decode("ascii"), object_pairs_hook=unique_object)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Invalid history encoding") from exc
    fields(data, "version events")
    if (type(data["version"]) is not int or data["version"] != 1
            or not isinstance(data["events"], list) or len(data["events"]) > MAX_EVENTS):
        raise ValueError("Invalid history schema")
    history = ()
    for event in data["events"]:
        if not isinstance(event, list) or len(event) != len(REQUIRED):
            raise ValueError("Invalid event")
        records = []
        for r in event:
            fields(r, "contract_id revision schema_version sha256 manifest_sha256 signature_sha256 key_sha256 signer_id reviewed_on")
            records.append(BundleReview(Artifact(r["contract_id"], r["revision"], r["schema_version"], r["sha256"]),
                r["manifest_sha256"], r["signature_sha256"], r["key_sha256"], r["signer_id"], review_date(r["reviewed_on"])))
        updated = advance(history, Selection(tuple(records)))
        if updated == history:
            raise ValueError("Duplicate event")
        history = updated
    return history


class SelectionStore:
    """Cooperating writer journal, not resistant to same-user rollback."""
    def __init__(self, environment, home):
        self.path = registry_path(environment, home).parent / "selection-history.json"
        self.bundles = BundleStore(environment, home)

    def _load_at(self, fd):
        try:
            raw = read_private(fd, self.path.name, MAX_BYTES)
        except FileNotFoundError:
            return ()
        return decode(raw)

    def load(self):
        try:
            with private_dir_fd(self.path.parent) as fd:
                return self._load_at(fd)
        except FileNotFoundError:
            return ()

    def revalidate(self, selection, anchors, *, today):
        if not isinstance(selection, Selection) or type(today) is not date:
            raise ValueError("Invalid selection")
        for record in selection.records:
            actual = self.bundles.load_reviewed(record.artifact.contract_id,
                record.artifact.revision, anchors, today=today)
            if actual != record:
                raise ValueError("Stored selection binding changed")
        return selection

    def select(self, selection, anchors, *, today, confirmed=False):
        if confirmed is not True:
            raise ValueError("Explicit selection required")
        from .storage_lock import writer_lock
        with writer_lock(self.path.parent, ".selection.lock") as fd:
            self.revalidate(selection, anchors, today=today)
            history = self._load_at(fd)
            updated = advance(history, selection)
            if updated == history:
                return selection
            raw = encode(updated)
            if self._load_at(fd) != history:
                raise ValueError("Selection history changed")
            atomic_replace(fd, self.path.name, raw)
            return selection

    def current(self, anchors, *, today):
        history = self.load()
        if not history:
            raise ValueError("No explicit selection")
        return self.revalidate(history[-1], anchors, today=today)
