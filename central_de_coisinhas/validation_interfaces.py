"""Read-only parity probe for the GUI's fixed assessment selection."""
import json
from .core import Action
from .cli_inspection import query, summary
from .source_coverage import Selection
from .registry import Registry
from .validation_integrated import TARGET


HEADERS = {
    "start": "Inicialização bloqueada: executor ainda indisponível.",
    "stop": "Encerramento bloqueado: executor ainda indisponível.",
}
CHECKS = ("identity_preserved", "target_preserved", "coverage_preserved",
          "action_preserved", "operation_blocked", "diagnostics_preserved",
          "policy_preserved")


def compare(report, rendered):
    labels = {"partial": "parcial", "unavailable": "indisponível",
              "not-inspected": "não investigado"}
    lines = rendered.splitlines()
    target = report["target"]
    action = report.get("action")
    action_preserved = action in HEADERS and [line for line in lines if line in HEADERS.values()] == [HEADERS[action]]
    return {"action_preserved": action_preserved,
            "identity_preserved": ("Identidade consistente: " +
                ("sim" if report["identity_consistent"] else "não")) in lines,
            "target_preserved": ("Unidade canônica: " + target["scope"] +
                                 ":" + target["name"]) in lines,
            "coverage_preserved": bool(report["coverage"]) and all(
                e["status"] in labels and
                e["source"] + ": " + labels[e["status"]] in lines
                for e in report["coverage"]),
            "operation_blocked": (report["safe_for_mutation"] is False
                and report["operation_status"] == "blocked"
                and action_preserved),
            "diagnostics_preserved": all(issue in lines for issue in report["issues"]),
            "policy_preserved": (report["local_policy"]["status"] == "not-registered"
                and "Política local: recurso não cadastrado" in lines)}


def collect():
    actions = {}
    for action in (Action.START, Action.STOP):
        checks = dict.fromkeys(CHECKS, False)
        try:
            from .gui_resources import describe_assessment
            report = summary(query(TARGET, action, Selection(units=(TARGET,))),
                             Registry())
            if report.get("action") == action.value:
                checks = compare(report, describe_assessment(report))
        except (ImportError, OSError, ValueError):
            pass
        actions[action.value] = checks
    return {"schema": 2, "actions": actions,
            "checks": {key: all(row[key] for row in actions.values()) for key in CHECKS},
            "safe_for_mutation": False,
            "limitations": ["two sequential real queries; shared summary and GUI formatter",
                            "empty in-memory registry; no personal policy read",
                            "no widget interaction or independent snapshot comparison",
                            "no authorization"]}


def main():
    print(json.dumps(collect(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
