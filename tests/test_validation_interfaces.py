import unittest
from central_de_coisinhas.validation_interfaces import compare


class InterfaceValidationTests(unittest.TestCase):
    def test_preserved_and_missing_fields(self):
        report = {"action": "stop", "target": {"scope": "system", "name": "example.service"},
                  "identity_consistent": True,
                  "coverage": [{"source": "tcp", "status": "not-inspected"}],
                  "safe_for_mutation": False, "operation_status": "blocked",
                  "issues": ["fixture-issue"],
                  "local_policy": {"status": "not-registered"}}
        rendered = "\n".join(("Identidade consistente: sim",
            "Unidade canônica: system:example.service", "tcp: não investigado",
            "Encerramento bloqueado: executor ainda indisponível.",
            "fixture-issue", "Política local: recurso não cadastrado"))
        self.assertTrue(all(compare(report, rendered).values()))
        self.assertFalse(compare(report, rendered.replace("tcp: não investigado",
                         "tcp: parcial"))["coverage_preserved"])
        self.assertFalse(compare(report, rendered.replace("fixture-issue", ""))[
                         "diagnostics_preserved"])

        start_report = dict(report, action="start")
        start_rendered = rendered.replace("Encerramento bloqueado", "Inicialização bloqueada")
        self.assertTrue(all(compare(start_report, start_rendered).values()))
        for wrong in (rendered, start_rendered + "\nEncerramento bloqueado: executor ainda indisponível."):
            checks = compare(start_report, wrong)
            self.assertFalse(checks["action_preserved"])
            self.assertFalse(checks["operation_blocked"])
        self.assertFalse(compare(dict(report, action="restart"), rendered)["action_preserved"])
