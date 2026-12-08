"""Private create-only contract import; selection never authorizes mutation."""
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import stat
import tempfile
from .contracts import Contract, decode_contract, token, MAX_BYTES
from .registry import private_directory, registry_path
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

    def check_directories(self, create=False):
        private_directory(self.directory.parent, create=create)
        private_directory(self.directory, create=create)

    def load(self, contract_id):
        path = self.path(contract_id)
        self.check_directories()
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
                raise PermissionError("Unsafe contract file")
            result = inspect(handle.read(MAX_BYTES + 1))
        if result.contract.contract_id != contract_id:
            raise ValueError("Contract identity mismatch")
        return result

    def names(self):
        try:
            self.check_directories()
        except FileNotFoundError:
            return ()
        names = []
        for path in sorted(self.directory.iterdir()):
            if path.suffix == ".json":
                self.load(path.stem)
                names.append(path.stem)
        return tuple(names)

    def import_confirmed(self, raw, reviewed: Inspection, *, confirmed=False):
        if confirmed is not True or not isinstance(reviewed, Inspection):
            raise ValueError("Explicit inspection and confirmation required")
        candidate = inspect(raw)
        if candidate != reviewed:
            raise ValueError("Contract changed after inspection")
        path = self.path(candidate.contract.contract_id)
        self.check_directories(create=True)
        fd, temporary = tempfile.mkstemp(prefix=".contract-", dir=self.directory)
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
