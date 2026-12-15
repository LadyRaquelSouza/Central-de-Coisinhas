"""Strict versioned manifest framing for future detached signature verification."""
from dataclasses import dataclass
from datetime import date
import json
from .contracts import fields, token, review_date
from .contract_trust import Artifact, identify
from .registry import unique_object

MAX_BYTES = 4096
DOMAIN = b"Central-de-Coisinhas/contract-manifest/v1\x00"


@dataclass(frozen=True)
class Manifest:
    artifact: Artifact
    signer_id: str
    issued_on: date

    def __post_init__(self):
        if not isinstance(self.artifact, Artifact):
            raise ValueError("Invalid artifact")
        token(self.signer_id)
        if type(self.issued_on) is not date:
            raise ValueError("Invalid issuance date")


def encode(manifest: Manifest) -> bytes:
    if not isinstance(manifest, Manifest):
        raise ValueError("Invalid manifest")
    a = manifest.artifact
    data = {
        "manifest_version": 1,
        "purpose": "distribution-contract",
        "contract_id": a.contract_id,
        "revision": a.revision,
        "schema_version": a.schema_version,
        "sha256": a.sha256,
        "signer_id": manifest.signer_id,
        "issued_on": manifest.issued_on.isoformat(),
    }
    raw = json.dumps(data, ensure_ascii=True, sort_keys=True,
                     separators=(",", ":")).encode("ascii")
    if len(raw) > MAX_BYTES:
        raise ValueError("Manifest too large")
    return raw


def decode(raw: bytes) -> Manifest:
    if not isinstance(raw, bytes) or not 1 <= len(raw) <= MAX_BYTES:
        raise ValueError("Invalid manifest size")
    try:
        data = json.loads(raw.decode("ascii"), object_pairs_hook=unique_object)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Invalid manifest encoding") from exc
    fields(data, "manifest_version purpose contract_id revision schema_version sha256 signer_id issued_on")
    if type(data["manifest_version"]) is not int or data["manifest_version"] != 1:
        raise ValueError("Unsupported manifest version")
    if data["purpose"] != "distribution-contract":
        raise ValueError("Invalid manifest purpose")
    result = Manifest(Artifact(data["contract_id"], data["revision"],
                               data["schema_version"], data["sha256"]),
                      data["signer_id"], review_date(data["issued_on"]))
    # One representation only; reject alternative whitespace, escaping and order.
    if encode(result) != raw:
        raise ValueError("Noncanonical manifest")
    return result


def signing_payload(raw: bytes) -> bytes:
    """Validate and frame exact manifest bytes. Does not sign or verify."""
    decode(raw)
    return DOMAIN + raw


def matches_contract(manifest_raw: bytes, contract_raw: bytes) -> bool:
    """Integrity binding only, not authentication or operational permission."""
    return decode(manifest_raw).artifact == identify(contract_raw)
