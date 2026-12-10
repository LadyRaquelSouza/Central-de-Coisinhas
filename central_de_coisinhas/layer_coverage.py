"""Conservative reference-layer coverage; never selects or trusts contracts."""
from dataclasses import dataclass
from .contract_layers import Composition
from .environment import Environment


@dataclass(frozen=True)
class Coverage:
    required: tuple[str, ...]
    issues: tuple[str, ...]

    @property
    def complete(self):
        return not self.issues

    @property
    def safe_for_mutation(self):
        return False


def check_reference_layers(environment: Environment, composition: Composition):
    """Check necessary layer identities, not authenticity or semantic coverage.

    For the initial Garuda KDE reference, require all three layers even if
    edition evidence is absent. Absence of a package observation is not proof
    of absence. Unsupported sessions and uncertain identities remain blocked.
    """
    if not isinstance(environment, Environment) or not isinstance(composition, Composition):
        raise ValueError("Invalid coverage input")
    dist = environment.distribution
    if dist is None or dist.identifier != "garuda":
        return Coverage((), ("reference-platform-unverified",))
    required = ("garuda", "garuda-kde", "garuda-dr460nized")
    issues = list(environment.issues)
    if environment.desktops != ("kde",):
        issues.append("reference-desktop-unverified")
    if environment.session_type not in ("wayland", "x11"):
        issues.append("reference-session-unverified")
    if not environment.systemd_user or not environment.systemd_system or "pacman" not in environment.package_tools:
        issues.append("reference-capabilities-unverified")
    if environment.edition_evidence != ("garuda-dr460nized",):
        issues.append("reference-settings-unverified")
    ids = tuple(c.contract_id for c in composition.contracts)
    if not ids or ids[0] != "garuda":
        issues.append("reference-base-missing")
    issues.extend("missing-layer:" + name for name in required if name not in ids)
    from .contract_store import compatibility
    for contract in composition.contracts:
        if contract.schema_version not in (2, 3):
            issues.append(contract.contract_id + ":unversioned-layer")
        issues.extend(contract.contract_id + ":" + issue
                      for issue in compatibility(contract, environment).issues)
    issues.extend(composition.issues)
    return Coverage(required, tuple(dict.fromkeys(issues)))
