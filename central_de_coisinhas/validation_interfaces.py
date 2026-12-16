"""Read-only parity probe for the GUI's fixed assessment selection."""
import json
from .core import Action
from .cli_inspection import query, summary
from .source_coverage import Selection
from .registry import Registry
from .validation_integrated import TARGET


def compare(report, rendered):
    labels = {"partial": "parcial", "unavailable": "indisponível",
              "not-inspected": "não investigado"}
    lines = rendered.splitlines()
    target = report["target"]
    return {"identity_preserved": ("Identidade consistente: " +
                ("sim" if report["identity_consistent"] else "não")) in lines,
            "target_preserved": ("Unidade canônica: " + target["scope"] +
                                 ":" + target["name"]) in lines,
            "coverage_preserved": bool(report["coverage"]) and all(
                e["status"] in labels and
                e["source"] + ": " + labels[e["status"]] in lines
                for e in report["coverage"]),
            "operation_blocked": (report["safe_for_mutation"] is False
                and report["operation_status"] == "blocked"
                and "Encerramento bloqueado: executor ainda indisponível." in lines),
            "diagnostics_preserved": all(issue in lines for issue in report["issues"]),
            "policy_preserved": (report["local_policy"]["status"] == "not-registered"
                and "Política local: recurso não cadastrado" in lines)}


def collect():
    checks = dict.fromkeys(("identity_preserved", "target_preserved",
                            "coverage_preserved", "operation_blocked",
                            "diagnostics_preserved", "policy_preserved"), False)
    try:
        from .gui_resources import describe_assessment
        report = summary(query(TARGET, Action.STOP, Selection(units=(TARGET,))),
                         Registry())
        checks = compare(report, describe_assessment(report))
    except (ImportError, OSError, ValueError):
        pass
    return {"schema": 1, "checks": checks, "safe_for_mutation": False,
            "limitations": ["single real query; shared summary and GUI formatter",
                            "empty in-memory registry; no personal policy read",
                            "no widget interaction or independent snapshot comparison",
                            "no authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
