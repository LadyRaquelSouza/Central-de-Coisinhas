"""Explicit local review of captured candidate bytes; no operational actions."""
from datetime import date
import json
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QLineEdit,
                               QPushButton, QPlainTextEdit, QFileDialog, QInputDialog)
from .contracts import MAX_BYTES
from .contract_manifest import MAX_BYTES as MANIFEST_MAX
from .review_input import capture
from .contract_signature import Anchor, MAX_ANCHORS
from .contract_review_report import MAX_EVIDENCE, MAX_EVIDENCE_BYTES
from .contracts import reference
from .contract_review_snapshot import snapshot


def evaluate(raw, date_text, inputs):
    today = date.fromisoformat(date_text)
    if today.isoformat() != date_text:
        raise ValueError("Invalid date")
    result = snapshot(raw, today=today, **inputs)
    rendered = json.dumps(json.loads(result.canonical), ensure_ascii=False,
                          indent=2, sort_keys=True)
    return result, "SHA-256: " + result.sha256 + "\n\n" + rendered


class ReviewPage(QWidget):
    def __init__(self, tasks):
        super().__init__()
        self.reviewed = None
        self.review_inputs = None
        self.tasks = tasks
        self.generation = 0
        self.inputs = {}
        self.optional_buttons = []
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Revisão editorial de contratos"))
        notice = QLabel("Somente leitura. Sem assinatura, instalação ou autorização. "
                        "Procedência de âncoras e alegações de evidência não autenticadas.")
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
        for label, handler in (("Adicionar âncora pública", self.add_anchor),
                               ("Adicionar evidência", self.add_evidence)):
            button = QPushButton(label)
            button.clicked.connect(handler)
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

    def add_anchor(self):
        self.clear_review()
        existing = self.inputs.get("anchors", ())
        if len(existing) >= MAX_ANCHORS:
            return
        signer, ok = QInputDialog.getText(self, "Âncora", "Identificador do signatário")
        if not ok:
            return
        scope, ok = QInputDialog.getText(self, "Âncora", "IDs de contratos separados por vírgula")
        if not ok:
            return
        def convert(raw):
            anchor = Anchor(signer, raw, tuple(x.strip() for x in scope.split(",")))
            if any(a.signer_id == anchor.signer_id or a.public_key == raw for a in existing):
                raise ValueError("Duplicate anchor")
            return anchor
        self.add_file_entry("anchors", existing, 32, convert)

    def add_evidence(self):
        self.clear_review()
        existing = self.inputs.get("evidence", ())
        if len(existing) >= MAX_EVIDENCE:
            return
        source, ok = QInputDialog.getText(self, "Evidência", "URL HTTPS declarada (não consultada)")
        if not ok:
            return
        claim, ok = QInputDialog.getText(self, "Evidência", "Alegação declarada")
        if not ok:
            return
        def convert(raw):
            reference(source)
            if not 1 <= len(claim) <= 512 or not claim.strip() or not claim.isprintable() or not raw:
                raise ValueError("Invalid evidence")
            entry = (source, claim, raw)
            if entry in existing:
                raise ValueError("Duplicate evidence")
            return entry
        self.add_file_entry("evidence", existing, MAX_EVIDENCE_BYTES, convert)

    def add_file_entry(self, key, existing, limit, convert):
        path, _ = QFileDialog.getOpenFileName(self, "Selecionar arquivo local")
        if not path:
            return
        generation = self.generation
        def deliver(entry, error):
            if generation != self.generation:
                return
            if error:
                self.output.setPlainText("Entrada complementar inválida.")
                return
            self.inputs[key] = existing + (entry,)
            self.update_status()
        if not self.tasks.submit(lambda: convert(capture(path, limit)), deliver):
            self.output.setPlainText("Aguarde a consulta em andamento.")

    def update_status(self):
        labels = {"baseline_raw": "contrato anterior", "manifest_raw": "manifesto",
                  "signature": "assinatura",
                  "anchors": f"âncoras ({len(self.inputs.get('anchors', ()))})",
                  "evidence": f"evidências ({len(self.inputs.get('evidence', ()))})"}
        self.input_status.setText("Entradas complementares: " +
                                  (", ".join(labels[k] for k in self.inputs) or "nenhuma"))

    def clear_review(self):
        self.generation += 1
        self.reviewed = None
        self.review_inputs = None
        self.output.clear()

    def inspect_bytes(self, raw):
        """Synchronous helper for existing direct tests; UI uses worker."""
        self.clear_review()
        date_text, inputs = self.reference_date.text(), dict(self.inputs)
        try:
            result, rendered = evaluate(raw, date_text, inputs)
        except (ValueError, UnicodeError):
            self.output.setPlainText("Candidato ou data inválidos. Nenhuma revisão disponível.")
            return
        self.reviewed = result
        self.review_inputs = (raw, date_text, inputs)
        self.output.setPlainText(rendered)

    def select_candidate(self):
        self.clear_review()
        path, _ = QFileDialog.getOpenFileName(self, "Selecionar candidato", "", "JSON (*.json)")
        if not path:
            return
        generation = self.generation
        date_text, inputs = self.reference_date.text(), dict(self.inputs)
        def work():
            raw = capture(path, MAX_BYTES)
            result, rendered = evaluate(raw, date_text, inputs)
            return raw, result, rendered
        def deliver(value, error):
            if generation != self.generation:
                return
            if error:
                self.output.setPlainText("Candidato ou data inválidos. Nenhuma revisão disponível.")
                return
            raw, result, rendered = value
            self.reviewed = result
            self.review_inputs = (raw, date_text, inputs)
            self.output.setPlainText(rendered)
        if not self.tasks.submit(work, deliver):
            self.output.setPlainText("Aguarde a consulta em andamento.")
