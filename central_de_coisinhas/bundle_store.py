"""Private create-only reviewed bundle storage, separate from legacy imports."""
import base64
import json
import os
import stat
import tempfile
from .contract_bundle import confirm, BundleReview
from .contracts import token, revision_number, MAX_BYTES, fields, review_date
from .contract_manifest import MAX_BYTES as MANIFEST_MAX
from .registry import registry_path, private_directory, unique_object

MAX_BUNDLE = 2 * MAX_BYTES


class BundleStore:
    def __init__(self, environment, home):
        self.directory = registry_path(environment, home).parent / "reviewed-bundles"

    def path(self, contract_id, revision):
        return self.directory / (token(contract_id) + "-" + str(revision_number(revision)) + ".json")

    def check_directories(self, create=False):
        private_directory(self.directory.parent, create=create)
        private_directory(self.directory, create=create)

    def import_confirmed(self, contract_raw, manifest_raw, signature, anchors, reviewed,
                         *, today, confirmed=False):
        record = confirm(contract_raw, manifest_raw, signature, anchors, reviewed,
                         today=today, confirmed=confirmed)
        data = {"version": 1, "contract": base64.b64encode(contract_raw).decode("ascii"),
                "manifest": base64.b64encode(manifest_raw).decode("ascii"),
                "signature": base64.b64encode(signature).decode("ascii"),
                "reviewed_on": record.reviewed_on.isoformat(),
                "key_sha256": record.key_sha256}
        raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("ascii")
        if len(raw) > MAX_BUNDLE:
            raise ValueError("Bundle too large")
        path = self.path(record.artifact.contract_id, record.artifact.revision)
        self.check_directories(create=True)
        fd, temporary = tempfile.mkstemp(prefix=".bundle-", dir=self.directory)
        try:
            with os.fdopen(fd, "wb") as handle:
                os.fchmod(handle.fileno(), 0o600)
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
            os.link(temporary, path)
            os.unlink(temporary)
            dirfd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(dirfd)
            finally:
                os.close(dirfd)
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
        return record

    def load_reviewed(self, contract_id, revision, anchors, *, today):
        return self.load_verified(contract_id, revision, anchors, today=today)[0]

    def load_verified(self, contract_id, revision, anchors, *, today):
        """Return review and contract decoded from the same verified bytes."""
        from .contract_bundle import prepare
        path = self.path(contract_id, revision)
        self.check_directories()
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
                raise PermissionError("Unsafe bundle file")
            raw = handle.read(MAX_BUNDLE + 1)
        if len(raw) > MAX_BUNDLE:
            raise ValueError("Bundle too large")
        try:
            data = json.loads(raw.decode("ascii"), object_pairs_hook=unique_object)
        except (UnicodeError, RecursionError) as exc:
            raise ValueError("Invalid bundle") from exc
        fields(data, "version contract manifest signature reviewed_on key_sha256")
        if type(data["version"]) is not int or data["version"] != 1:
            raise ValueError("Unsupported bundle version")
        parts = []
        for name, limit in (("contract", MAX_BYTES), ("manifest", MANIFEST_MAX), ("signature", 64)):
            value = data[name]
            if not isinstance(value, str):
                raise ValueError("Invalid bundle field")
            part = base64.b64decode(value, validate=True)
            if len(part) > limit or base64.b64encode(part).decode("ascii") != value:
                raise ValueError("Invalid bundle encoding")
            parts.append(part)
        record = prepare(*parts, anchors, today=today)
        reviewed_on = review_date(data["reviewed_on"])
        from .contract_manifest import decode
        if (reviewed_on > today or reviewed_on < decode(parts[1]).issued_on
                or record.key_sha256 != data["key_sha256"]
                or record.artifact.contract_id != contract_id or record.artifact.revision != revision):
            raise ValueError("Stored bundle binding mismatch")
        from .contracts import decode_contract
        return (BundleReview(record.artifact, record.manifest_sha256, record.signature_sha256,
                             record.key_sha256, record.signer_id, reviewed_on),
                decode_contract(parts[0]))
