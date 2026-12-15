"""Private create-only reviewed bundle storage, separate from legacy imports."""
import base64
import json
from .contract_bundle import confirm, BundleReview
from .contracts import token, revision_number, MAX_BYTES, fields, review_date
from .contract_manifest import MAX_BYTES as MANIFEST_MAX
from .registry import registry_path, unique_object
from .private_storage import atomic_create, private_dir_fd, read_private

MAX_BUNDLE = 2 * MAX_BYTES


class BundleStore:
    def __init__(self, environment, home):
        self.directory = registry_path(environment, home).parent / "reviewed-bundles"

    def path(self, contract_id, revision):
        return self.directory / (token(contract_id) + "-" + str(revision_number(revision)) + ".json")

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
        with private_dir_fd(self.directory, create=True, private_parent=True) as fd:
            atomic_create(fd, path.name, raw)
        return record

    def load_reviewed(self, contract_id, revision, anchors, *, today):
        return self.load_verified(contract_id, revision, anchors, today=today)[0]

    def load_verified(self, contract_id, revision, anchors, *, today):
        """Return review and contract decoded from the same verified bytes."""
        from .contract_bundle import prepare
        path = self.path(contract_id, revision)
        with private_dir_fd(self.directory, private_parent=True) as fd:
            raw = read_private(fd, path.name, MAX_BUNDLE)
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
