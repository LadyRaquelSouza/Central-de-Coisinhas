"""Private create-only contract import; selection never authorizes mutation."""
from contextlib import ExitStack
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
from .contracts import Contract, decode_contract, token, MAX_BYTES
from .private_storage import atomic_create, private_dir_fd, read_private
from .registry import registry_path
from .environment import Environment


@dataclass(frozen=True)
class Inspection:
    contract: Contract
    digest: str


@dataclass(frozen=True)
class Compatibility:
    compatible: bool
    issues: tuple[str, ...]

    @property
    def safe_for_mutation(self):
        return False


def inspect(raw):
    return Inspection(decode_contract(raw), hashlib.sha256(raw).hexdigest())


def compatibility(contract: Contract, environment: Environment):
    issues = []
    dist = environment.distribution
    if dist is None or dist.identifier != contract.distribution_id:
        issues.append("distribution-mismatch")
    else:
        if dist.version not in contract.versions:
            issues.append("version-mismatch")
        if dist.variant not in contract.variants:
            issues.append("variant-mismatch")
        if contract.builds is not None and dist.build not in contract.builds:
            issues.append("build-mismatch")
    available = {
        "systemd-user": environment.systemd_user,
        "systemd-system": environment.systemd_system,
        "pacman": "pacman" in environment.package_tools,
        "kde": "kde" in environment.desktops,
    }
    for capability in contract.capabilities:
        if not available.get(capability, False):
            issues.append("missing:" + capability)
    if environment.issues:
        issues.extend("environment:" + issue for issue in environment.issues)
    return Compatibility(not issues, tuple(issues))


class ContractStore:
    """Imported files are untrusted data, separate from bundled contracts."""
    def __init__(self, environment, home: Path):
        self.directory = registry_path(environment, home).parent / "contracts"

    def path(self, contract_id):
        return self.directory / (token(contract_id) + ".json")

    def _load_from(self, directory, contract_id):
        name = self.path(contract_id).name
        result = inspect(read_private(directory, name, MAX_BYTES))
        if result.contract.contract_id != contract_id:
            raise ValueError("Contract identity mismatch")
        return result

    def load(self, contract_id):
        token(contract_id)
        with private_dir_fd(self.directory, private_parent=True) as directory:
            return self._load_from(directory, contract_id)

    def names(self):
        # Missing directory is an empty store; failures validating entries are not.
        with ExitStack() as stack:
            try:
                directory = stack.enter_context(
                    private_dir_fd(self.directory, private_parent=True))
            except FileNotFoundError:
                return ()
            names = []
            for entry in sorted(os.listdir(directory)):
                path = Path(entry)
                if path.suffix == ".json":
                    self._load_from(directory, path.stem)
                    names.append(path.stem)
            return tuple(names)

    def import_confirmed(self, raw, reviewed: Inspection, *, confirmed=False):
        if confirmed is not True or not isinstance(reviewed, Inspection):
            raise ValueError("Explicit inspection and confirmation required")
        candidate = inspect(raw)
        if candidate != reviewed:
            raise ValueError("Contract changed after inspection")
        name = self.path(candidate.contract.contract_id).name
        with private_dir_fd(self.directory, create=True, private_parent=True) as directory:
            atomic_create(directory, name, raw)
        return candidate

    def select(self, contract_id, environment, *, reviewed_digest, confirmed=False):
        """Explicit session selection; no persistent activation or trust upgrade."""
        if confirmed is not True:
            raise ValueError("Explicit selection required")
        candidate = self.load(contract_id)
        if candidate.digest != reviewed_digest:
            raise ValueError("Stored contract differs from reviewed contract")
        result = compatibility(candidate.contract, environment)
        if not result.compatible:
            raise ValueError("Contract incompatible")
        return candidate
