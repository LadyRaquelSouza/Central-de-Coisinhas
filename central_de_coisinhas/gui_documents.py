"""Local profile and snapshot editing, without service mutations."""
import os
from pathlib import Path
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QComboBox, QPushButton, QPlainTextEdit, QListWidget, QCheckBox)
from .core import Resource, Scope, Runtime, Startup
from .profiles import Desired, Profile, capture, encode_document, validate_name
from .document_store import DocumentStore
from .registry import read_registry, registry_path
from .systemd import SystemdObserver


class DocumentBackend:
    def __init__(self, environment=None, home=None, observer=None):
        self.environment = dict(os.environ if environment is None else environment)
        self.home = Path.home() if home is None else home
        self.observer = observer

    def store(self, kind):
        return DocumentStore(self.environment, self.home, kind)

    def registered(self):
        return {e.resource for e in read_registry(registry_path(self.environment, self.home)).entries}

    def save_profile(self, name, entries, replace=False):
        profile = Profile(name, entries)
        if not entries or not {e.resource for e in entries} <= self.registered():
            raise ValueError("Unregistered or empty profile")
        self.store("profile").save(profile, replace=replace)
        return "Perfil salvo. Nenhum serviço alterado."

    def snapshot(self, name):
        validate_name(name)
        resources = self.registered()
        if not resources or any(r.adapter != "systemd" for r in resources):
            raise ValueError("Capture requires a nonempty systemd registry")
        if len(resources) > 50:
            raise ValueError("Capture exceeds 50 resource limit")
        observer = self.observer or SystemdObserver()
        observations = tuple(observer.observe(r) for r in sorted(resources,
            key=lambda r: (r.scope.value, r.identifier)))
        document = capture(name, observations)
        self.store("snapshot").save(document)
        return "Snapshot salvo. Estados indisponíveis são preservados."


class DocumentPage(QWidget):
    def __init__(self, tasks, kind, backend=None):
        super().__init__()
        self.tasks, self.kind = tasks, kind
        self.backend = backend if backend is not None else DocumentBackend()
        self.entries = []
        self.controls = []
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Perfis" if kind == "profile" else "Snapshots"))
        self.name = QLineEdit()
        self.name.setPlaceholderText("Nome do documento")
        self.name.setAccessibleName("Nome do documento")
        layout.addWidget(self.name)
        self.controls.append(self.name)
        if kind == "profile":
            row = QHBoxLayout()
            self.identifier = QLineEdit()
            self.identifier.setPlaceholderText("example.service")
            self.scope = QComboBox()
            self.scope.addItem("Usuário", Scope.USER.value)
            self.scope.addItem("Sistema", Scope.SYSTEM.value)
            self.runtime = QComboBox()
            self.startup = QComboBox()
            for combo, options in ((self.runtime, (("Não alterar execução", None), ("Ativo", "active"), ("Inativo", "inactive"))),
                                   (self.startup, (("Não alterar início", None), ("Habilitado", "enabled"), ("Desabilitado", "disabled")))):
                for label, value in options:
                    combo.addItem(label, value)
            for widget in (self.identifier, self.scope, self.runtime, self.startup):
                row.addWidget(widget)
                self.controls.append(widget)
            layout.addLayout(row)
            self.draft = QListWidget()
            layout.addWidget(self.draft)
            self.controls.append(self.draft)
            row = QHBoxLayout()
            self.button(row, "Adicionar recurso", self.add_entry)
            self.button(row, "Remover selecionado", self.remove_entry)
            layout.addLayout(row)
            self.replace = QCheckBox("Substituir perfil existente")
            layout.addWidget(self.replace)
            self.controls.append(self.replace)
        row = QHBoxLayout()
        self.button(row, "Listar", self.list_documents)
        self.button(row, "Consultar", self.show_document)
        self.button(row, "Salvar perfil" if kind == "profile" else "Capturar snapshot", self.save)
        layout.addLayout(row)
        self.status = QLabel("Operações reais bloqueadas; documentos locais apenas.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)
        tasks.busy_changed.connect(self.set_busy)

    def button(self, layout, label, callback):
        button = QPushButton(label)
        button.clicked.connect(callback)
        layout.addWidget(button)
        self.controls.append(button)

    def set_busy(self, busy):
        for widget in self.controls:
            widget.setEnabled(not busy)

    def add_entry(self):
        try:
            resource = Resource("systemd", Scope(self.scope.currentData()), self.identifier.text().strip())
            runtime, startup = self.runtime.currentData(), self.startup.currentData()
            entry = Desired(resource, Runtime(runtime) if runtime else None,
                            Startup(startup) if startup else None)
            if any(e.resource == resource for e in self.entries):
                raise ValueError("Duplicate resource")
        except ValueError:
            self.status.setText("Recurso inválido, repetido ou sem estado desejado.")
            return
        self.entries.append(entry)
        self.draft.addItem(f"{resource.scope.value} | {resource.identifier} | {runtime or '-'} | {startup or '-'}")

    def remove_entry(self):
        index = self.draft.currentRow()
        if index >= 0:
            self.entries.pop(index)
            self.draft.takeItem(index)

    def launch(self, operation):
        self.output.clear()
        self.status.setText("Processando…")
        if not self.tasks.submit(operation, self.result):
            self.status.setText("Outra tarefa está em andamento.")

    def result(self, value, error):
        self.status.setText(error or "Concluído.")
        self.output.setPlainText("" if error else str(value))

    def list_documents(self):
        self.launch(lambda: "\n".join(self.backend.store(self.kind).names()) or "Nenhum documento.")

    def show_document(self):
        name = self.name.text().strip()
        self.launch(lambda: encode_document(self.backend.store(self.kind).load(name)).decode("utf-8"))

    def save(self):
        name = self.name.text().strip()
        if self.kind == "profile":
            entries, replace = tuple(self.entries), self.replace.isChecked()
            self.launch(lambda: self.backend.save_profile(name, entries, replace))
        else:
            self.launch(lambda: self.backend.snapshot(name))
