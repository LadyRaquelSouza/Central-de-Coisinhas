"""Explicit positive selection of audit evidence. Never publishes automatically."""
import argparse
import json
import os
from pathlib import Path
import stat
import sys
from .audit import MAX_REPORT, PACKAGE
from .registry import unique_object, private_directory
from .environment import TOKEN
from .inventory import valid_unit
from .xdg import valid_id

MAX_SELECTION = 1024


def read_json(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError("Expected regular file")
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Input exceeds limit")
    return json.loads(raw, object_pairs_hook=unique_object)


def checked_list(value, validator):
    if not isinstance(value, list) or len(value) > MAX_SELECTION:
        raise ValueError("Invalid selection")
    if any(not isinstance(x, str) or not validator(x) for x in value):
        raise ValueError("Invalid selected identity")
    if len(set(value)) != len(value):
        raise ValueError("Duplicate selection")
    return value


def unit_key(value):
    scope, sep, name = value.partition(":")
    return bool(sep and scope in ("user", "system") and valid_unit(name))


def filter_report(report, selection):
    if (not isinstance(report, dict) or type(report.get("schema_version")) is not int
            or report["schema_version"] != 1 or report.get("classification") != "private-local-audit"):
        raise ValueError("Invalid private report")
    if not isinstance(selection, dict) or set(selection) != {"packages", "units", "autostart", "distribution"}:
        raise ValueError("Invalid selection fields")
    packages = checked_list(selection["packages"], PACKAGE.fullmatch)
    units = checked_list(selection["units"], unit_key)
    autostart = checked_list(selection["autostart"], valid_id)
    if type(selection["distribution"]) is not bool:
        raise ValueError("Invalid distribution flag")
    installed = report.get("installed_packages", [])
    unit_rows = report.get("units", [])
    xdg_rows = report.get("autostart", [])
    # Emit only selected identities, not runtime states, paths, reasons or arbitrary metadata.
    present_units = {(u["scope"], u["name"]) for u in unit_rows}
    present_xdg = {e["identifier"] for e in xdg_rows if e.get("user_override") is False}
    result = {
        "schema_version": 1,
        "classification": "review-required-audit-evidence",
        "packages_observed": [p for p in packages if p in installed],
        "units_observed": [u for u in units if tuple(u.split(":", 1)) in present_units],
        "global_autostart_observed": [a for a in autostart if a in present_xdg],
    }
    if selection["distribution"]:
        dist = report.get("environment", {}).get("distribution")
        if not isinstance(dist, dict):
            raise ValueError("Distribution unavailable")
        identifier = dist.get("identifier")
        if not isinstance(identifier, str) or not TOKEN.fullmatch(identifier):
            raise ValueError("Invalid distribution")
        result["distribution_id"] = identifier
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate selected evidence for manual privacy review")
    parser.add_argument("--audit", required=True, type=Path)
    parser.add_argument("--selection", required=True, type=Path)
    parser.add_argument("--private-dir", required=True, type=Path)
    parser.add_argument("--confirm-review", action="store_true")
    args = parser.parse_args(argv)
    if not args.confirm_review or not args.private_dir.is_absolute():
        parser.error("Explicit review acknowledgement and absolute private directory required")
    try:
        report = read_json(args.audit, MAX_REPORT)
        selection = read_json(args.selection, MAX_REPORT)
        result = filter_report(report, selection)
        private_directory(args.private_dir, create=True)
        fd = os.open(args.private_dir / "review.json",
                     os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2, ensure_ascii=True)
            handle.write("\n")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        print("Filtragem não concluída; verifique os arquivos e a seleção.", file=sys.stderr)
        return 1
    print("Evidências selecionadas salvas. Revise antes de compartilhar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
