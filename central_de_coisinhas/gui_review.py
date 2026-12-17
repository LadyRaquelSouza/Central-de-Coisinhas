"""Explicit local review of captured candidate bytes; no operational actions."""
from datetime import date
import json
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QLineEdit,
                               QPushButton, QPlainTextEdit, QFileDialog)
from .contracts import MAX_BYTES
from .contract_review_snapshot import snapshot


class ReviewPage(QWidget):
    def __init__(self):
        super().__init__()
        self.reviewed = None
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Revisão editorial de contratos"))
        notice = QLabel("Somente leitura. Sem assinatura, instalação ou autorização. "
                        "Nesta etapa: candidato sem manifesto, âncoras ou evidências.")
        notice.setWordWrap(True)
        layout.addWidget(notice)
        self.reference_date = QLineEdit(date.today().isoformat())
        self.reference_date.setAccessibleName("Data de referência declarada")
        layout.addWidget(QLabel("Data de referência declarada (AAAA-MM-DD)"))
        layout.addWidget(self.reference_date)
        self.choose = QPushButton("Selecionar candidato JSON")
        layout.addWidget(self.choose)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setAccessibleName("Relatório integral de revisão")
        layout.addWidget(self.output, 1)
        self.clear_button = QPushButton("Cancelar / limpar revisão")
        layout.addWidget(self.clear_button)
        self.choose.clicked.connect(self.select_candidate)
        self.clear_button.clicked.connect(self.clear_review)
        self.reference_date.textChanged.connect(self.clear_review)

    def clear_review(self):
        self.reviewed = None
        self.output.clear()

    def inspect_bytes(self, raw):
        self.clear_review()
        try:
            today = date.fromisoformat(self.reference_date.text())
            if today.isoformat() != self.reference_date.text():
                raise ValueError("Invalid date")
            result = snapshot(raw, today=today)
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
        try:
            with open(path, "rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        except OSError:
            self.output.setPlainText("Não foi possível ler o candidato.")
            return
        self.inspect_bytes(raw)
