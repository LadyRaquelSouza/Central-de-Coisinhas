"""Explicit local review of captured candidate bytes; no operational actions."""
from datetime import date
import json
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QLineEdit,
                               QPushButton, QPlainTextEdit, QFileDialog)
from .contracts import MAX_BYTES
from .contract_manifest import MAX_BYTES as MANIFEST_MAX
from .review_input import capture
from .contract_review_snapshot import snapshot


class ReviewPage(QWidget):
    def __init__(self, tasks):
        super().__init__()
        self.reviewed = None
        self.tasks = tasks
        self.generation = 0
        self.inputs = {}
        self.optional_buttons = []
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Revisão editorial de contratos"))
        notice = QLabel("Somente leitura. Sem assinatura, instalação ou autorização. "
                        "Âncoras e evidências ainda indisponíveis nesta interface.")
        notice.setWordWrap(True)
        layout.addWidget(notice)
        self.reference_date = QLineEdit(date.today().isoformat())
        self.reference_date.setAccessibleName("Data de referência declarada")
        layout.addWidget(QLabel("Data de referência declarada (AAAA-MM-DD)"))
        layout.addWidget(self.reference_date)
        self.choose = QPushButton("Selecionar candidato JSON")
        layout.addWidget(self.choose)
        for key, label, limit in (("baseline_raw", "Contrato anterior", MAX_BYTES),
                                  ("manifest_raw", "Manifesto", MANIFEST_MAX),
                                  ("signature", "Assinatura binária", 64)):
            button = QPushButton("Selecionar " + label)
            button.clicked.connect(lambda checked=False, k=key, l=limit: self.select_optional(k, l))
            layout.addWidget(button)
            self.optional_buttons.append(button)
        self.input_status = QLabel("Entradas complementares: nenhuma")
        layout.addWidget(self.input_status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName("Relatório integral de revisão")
        layout.addWidget(self.output, 1)
        self.clear_button = QPushButton("Cancelar / limpar revisão")
        layout.addWidget(self.clear_button)
        self.choose.clicked.connect(self.select_candidate)
        self.clear_button.clicked.connect(self.reset_inputs)
        self.reference_date.textChanged.connect(self.clear_review)
        self.tasks.busy_changed.connect(self.set_busy)
        self.set_busy(self.tasks.busy)

    def set_busy(self, busy):
        for button in [self.choose] + self.optional_buttons:
            button.setEnabled(not busy)

    def reset_inputs(self):
        self.inputs.clear()
        self.input_status.setText("Entradas complementares: nenhuma")
        self.clear_review()

    def select_optional(self, key, limit):
        self.clear_review()
        self.inputs.pop(key, None)
        self.update_status()
        path, _ = QFileDialog.getOpenFileName(self, "Selecionar entrada complementar")
        if not path:
            return
        generation = self.generation
        def deliver(raw, error):
            if generation != self.generation:
                return
            if error or not raw or (key == "signature" and len(raw) != 64):
                self.output.setPlainText("Entrada complementar inválida.")
                return
            self.inputs[key] = raw
            self.update_status()
        if not self.tasks.submit(lambda: capture(path, limit), deliver):
            self.output.setPlainText("Aguarde a consulta em andamento.")

    def update_status(self):
        labels = {"baseline_raw": "contrato anterior", "manifest_raw": "manifesto",
                  "signature": "assinatura"}
        self.input_status.setText("Entradas complementares: " +
                                  (", ".join(labels[k] for k in self.inputs) or "nenhuma"))

    def clear_review(self):
        self.generation += 1
        self.reviewed = None
        self.output.clear()

    def inspect_bytes(self, raw):
        self.clear_review()
        try:
            today = date.fromisoformat(self.reference_date.text())
            if today.isoformat() != self.reference_date.text():
                raise ValueError("Invalid date")
            result = snapshot(raw, today=today, **self.inputs)
            report = json.loads(result.canonical)
            rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
        except (ValueError, UnicodeError):
            self.output.setPlainText("Candidato ou data inválidos. Nenhuma revisão disponível.")
            return
        self.reviewed = result
        self.output.setPlainText("SHA-256: " + result.sha256 + "\n\n" + rendered)

    def select_candidate(self):
        self.clear_review()
        path, _ = QFileDialog.getOpenFileName(self, "Selecionar candidato", "", "JSON (*.json)")
        if not path:
            return
        generation = self.generation
        def deliver(raw, error):
            if generation != self.generation:
                return
            if error:
                self.output.setPlainText("Não foi possível ler o candidato.")
            else:
                self.inspect_bytes(raw)
        if not self.tasks.submit(lambda: capture(path, MAX_BYTES), deliver):
            self.output.setPlainText("Aguarde a consulta em andamento.")
