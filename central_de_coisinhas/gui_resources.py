"""Explicit resource queries and protected local registration."""
import os
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QLineEdit, QPushButton,
    QLabel, QPlainTextEdit, QDialog, QCheckBox, QDialogButtonBox, QMessageBox,
)
from .core import Resource, Scope, Action, Policy
from .policy_edit import save as save_policy
from .protection import FUNDAMENTAL
from .relation_graph import Node
from .source_coverage import Selection
from .cli_inspection import query as inspect_query, summary
from .registry import Registration, registry_path, read_registry, update_registry
from .systemd import SystemdObserver
from .xdg import config_roots, discover


class ResourceBackend:
    def __init__(self, environment=None, home=None):
        self.environment = dict(os.environ if environment is None else environment)
        self.home = Path.home() if home is None else home

    def registry(self):
        return read_registry(registry_path(self.environment, self.home))

    def register(self, resource):
        path = registry_path(self.environment, self.home)
        update_registry(path, lambda registry: registry.register(resource))
        return "Cadastro criado. Protegido; nenhuma operação autorizada."

    def load_policy(self, resource):
        Registration(resource)
        entry = next((e for e in self.registry().entries if e.resource == resource), None)
        if entry is None:
            raise ValueError("Resource not registered")
        return entry.policy

    def update_policy(self, resource, policy, expected):
        save_policy(registry_path(self.environment, self.home), resource, policy, expected=expected)
        return "Política local salva. Nenhuma operação autorizada."

    def observe(self, resource):
        Registration(resource)
        if resource.adapter == "systemd":
            obs = SystemdObserver().observe(resource)
            return f"Execução: {obs.runtime.value}\nInicialização: {obs.startup.value}"
        inventory = self.autostart()
        if not inventory.complete:
            return "Inventário incompleto; estado desconhecido."
        for entry in inventory.entries:
            if entry.identifier == resource.identifier:
                return f"Inicialização XDG: {entry.eligibility.value}\nExecução: não consultada."
        return "Entrada não encontrada."

    def assess_stop(self, resource):
        return self.assess(resource, Action.STOP)

    def assess_start(self, resource):
        return self.assess(resource, Action.START)

    def assess(self, resource, action):
        if not isinstance(action, Action) or action not in (Action.START, Action.STOP):
            raise ValueError("Unsupported assessment action")
        Registration(resource)
        if resource.adapter != "systemd":
            raise ValueError("Systemd unit required")
        target = Node(resource.scope, resource.identifier)
        result = summary(inspect_query(target, action, Selection(units=(target,))), self.registry())
        if result.get("action") != action.value:
            raise ValueError("Assessment action mismatch")
        return describe_assessment(result)

    def autostart(self):
        desktops = tuple(x for x in self.environment.get("XDG_CURRENT_DESKTOP", "").split(":") if x)
        return discover(config_roots(self.environment, self.home), desktops)


def describe_assessment(result):
    action = result.get("action")
    labels_by_action = {Action.START.value: "Inicialização", Action.STOP.value: "Encerramento"}
    if action not in labels_by_action:
        raise ValueError("Unsupported assessment action")
    lines = [labels_by_action[action] + " bloqueado: executor ainda indisponível." if action == Action.STOP.value
             else "Inicialização bloqueada: executor ainda indisponível.",
             "Investigação parcial, sem autorização operacional.",
             "Identidade consistente: " + ("sim" if result["identity_consistent"] else "não"),
             "Unidade canônica: " + result["target"]["scope"] + ":" + result["target"]["name"],
             "", "Cobertura:"]
    policy = result.get("local_policy", {})
    policy_labels = {"not-registered": "recurso não cadastrado", "protected": "protegido pelo usuário",
                     "alias-protected": "nome alternativo protegido", "action-not-allowed": "ação não permitida",
                     "identity-inconsistent": "identidade inconsistente", "local-intent-only": "intenção local favorável; sem autorização",
                     "identity-unavailable": "identidade indisponível"}
    lines.insert(2, "Política local: " + policy_labels.get(policy.get("status"), "indisponível"))
    labels = {"partial": "parcial", "unavailable": "indisponível",
              "not-inspected": "não investigado"}
    for entry in result["coverage"]:
        lines.append(entry["source"] + ": " + labels.get(entry["status"], "desconhecida"))
    lines.extend(("", "Unidades potencialmente afetadas ou associadas:"))
    for row in result["units"]:
        kinds = []
        if row["graph_affected"]:
            kinds.append("impacto potencial")
        if row["tcp_association"] or row["unix_association"]:
            kinds.append("associação contextual")
        lines.append(row["node"]["scope"] + ":" + row["node"]["name"] + " | " + ", ".join(kinds))
    if not result["units"]:
        lines.append("Nenhuma correspondência nesta seleção; não comprova ausência de risco.")
    lines.extend(("", "Limitações e diagnósticos:", *result["issues"]))
    return "\n".join(lines)


class PolicyDialog(QDialog):
    def __init__(self, resource, current, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Editar política local")
        self.fundamental = any(rule.resource == resource for rule in FUNDAMENTAL)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"{resource.adapter} | {resource.scope.value} | {resource.identifier}"))
        note = QLabel("Permissões desejadas não autorizam execução nem anulam proteções obrigatórias.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.protect = QCheckBox("Manter recurso protegido")
        self.protect.setChecked(current.protected or self.fundamental)
        self.protect.setEnabled(not self.fundamental)
        layout.addWidget(self.protect)
        labels = {Action.START: "Iniciar", Action.STOP: "Encerrar",
                  Action.RESTART: "Reiniciar", Action.ENABLE: "Habilitar inicialização",
                  Action.DISABLE: "Desabilitar inicialização"}
        self.actions = {}
        for action, label in labels.items():
            if resource.adapter == "xdg" and action not in (Action.ENABLE, Action.DISABLE):
                continue
            check = QCheckBox(label)
            check.setChecked(action in current.allowed and not self.protect.isChecked())
            self.actions[action] = check
            layout.addWidget(check)
            check.toggled.connect(self.refresh)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                        QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.confirm)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.protect.toggled.connect(self.refresh)
        self.refresh()

    def refresh(self):
        protected = self.protect.isChecked()
        for check in self.actions.values():
            check.setEnabled(not protected)
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setEnabled(
            protected or any(check.isChecked() for check in self.actions.values()))

    def policy(self):
        if self.protect.isChecked():
            return Policy()
        allowed = frozenset(action for action, check in self.actions.items() if check.isChecked())
        if not allowed or self.fundamental:
            raise ValueError("Invalid policy")
        return Policy(allowed, False)

    def confirm(self):
        if QMessageBox.question(self, "Confirmar política",
                "Salvar somente a configuração local? Nenhum serviço será alterado.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            self.accept()


class ResourcePage(QWidget):
    def __init__(self, tasks, backend=None):
        super().__init__()
        self.tasks = tasks
        self.backend = backend if backend is not None else ResourceBackend()
        layout = QVBoxLayout(self)
        title = QLabel("Recursos")
        layout.addWidget(title)
        row = QHBoxLayout()
        self.adapter = QComboBox()
        self.adapter.addItem("Systemd", "systemd")
        self.adapter.addItem("XDG Autostart", "xdg")
        self.scope = QComboBox()
        self.scope.addItem("Usuário", Scope.USER.value)
        self.scope.addItem("Sistema", Scope.SYSTEM.value)
        self.identifier = QLineEdit()
        self.identifier.setPlaceholderText("example.service")
        self.identifier.setAccessibleName("Identificador do recurso")
        for widget in (self.adapter, self.scope, self.identifier):
            row.addWidget(widget)
        layout.addLayout(row)
        actions = QHBoxLayout()
        self.query_button = QPushButton("Consultar")
        self.register_button = QPushButton("Cadastrar protegido")
        self.list_button = QPushButton("Listar cadastro")
        self.xdg_button = QPushButton("Descobrir XDG")
        for button in (self.query_button, self.register_button, self.list_button, self.xdg_button):
            actions.addWidget(button)
        layout.addLayout(actions)
        assessment = QHBoxLayout()
        self.assessment_generation = 0
        self.assess_start_button = QPushButton("Avaliar inicialização")
        self.start_button = QPushButton("Iniciar serviço")
        self.start_button.setEnabled(False)
        self.start_button.setToolTip("Indisponível: executor protegido ainda não validado.")
        assessment.addWidget(self.assess_start_button)
        assessment.addWidget(self.start_button)
        layout.addLayout(assessment)
        assessment = QHBoxLayout()
        self.assess_button = QPushButton("Avaliar encerramento")
        self.stop_button = QPushButton("Encerrar serviço")
        self.stop_button.setEnabled(False)
        self.stop_button.setToolTip("Indisponível: executor protegido ainda não validado.")
        assessment.addWidget(self.assess_button)
        assessment.addWidget(self.stop_button)
        self.policy_button = QPushButton("Editar política")
        assessment.addWidget(self.policy_button)
        layout.addLayout(assessment)
        self.status = QLabel("Consultas somente sob demanda. Sem alterações de serviços.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)
        self.adapter.currentIndexChanged.connect(self.update_scope)
        self.query_button.clicked.connect(self.query)
        self.register_button.clicked.connect(self.register)
        self.list_button.clicked.connect(self.list_registry)
        self.xdg_button.clicked.connect(self.list_xdg)
        self.assess_start_button.clicked.connect(self.assess_start)
        self.assess_button.clicked.connect(self.assess_stop)
        self.policy_button.clicked.connect(self.edit_policy)
        self.identifier.textChanged.connect(self.invalidate_assessment)
        self.scope.currentIndexChanged.connect(self.invalidate_assessment)
        self.adapter.currentIndexChanged.connect(self.invalidate_assessment)
        tasks.busy_changed.connect(self.set_busy)
        self.update_scope()

    def update_scope(self):
        xdg = self.adapter.currentData() == "xdg"
        if xdg:
            self.scope.setCurrentIndex(0)
        self.scope.setEnabled(not xdg and not self.tasks.busy)
        self.assess_start_button.setEnabled(not xdg and not self.tasks.busy)
        self.start_button.setEnabled(False)
        self.assess_button.setEnabled(not xdg and not self.tasks.busy)
        self.stop_button.setEnabled(False)
        self.identifier.setPlaceholderText("example.desktop" if xdg else "example.service")

    def set_busy(self, busy):
        for widget in (self.adapter, self.identifier, self.query_button, self.register_button,
                       self.list_button, self.xdg_button, self.policy_button):
            widget.setEnabled(not busy)
        self.update_scope()
        if not busy and getattr(self, "pending_policy", None) is not None:
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, self.open_pending_policy)

    def selected(self):
        resource = Resource(self.adapter.currentData(), Scope(self.scope.currentData()), self.identifier.text().strip())
        Registration(resource)
        return resource

    def launch(self, operation):
        self.output.clear()
        self.status.setText("Processando…")
        if not self.tasks.submit(operation, self.show_result):
            self.status.setText("Outra consulta está em andamento.")

    def show_result(self, value, error):
        self.status.setText(error or "Concluído.")
        self.output.setPlainText("" if error else str(value))

    def query(self):
        try:
            resource = self.selected()
        except ValueError:
            self.status.setText("Identificador ou escopo inválido.")
            self.output.clear()
            return
        self.launch(lambda: self.backend.observe(resource))

    def invalidate_assessment(self):
        self.assessment_generation += 1
        self.start_button.setEnabled(False)
        self.pending_policy = None
        self.stop_button.setEnabled(False)
        self.output.clear()
        self.status.setText("Seleção alterada; avaliação anterior invalidada.")

    def assess_start(self):
        self.assess_action(Action.START)

    def assess_stop(self):
        self.assess_action(Action.STOP)

    def assess_action(self, action):
        if action not in (Action.START, Action.STOP):
            raise ValueError("Unsupported assessment action")
        if self.tasks.busy:
            return
        try:
            resource = self.selected()
            if resource.adapter != "systemd":
                raise ValueError("Systemd unit required")
        except ValueError:
            self.show_result(None, "Selecione uma unidade systemd válida.")
            return
        self.output.clear()
        self.assessment_generation += 1
        generation = self.assessment_generation
        self.status.setText("Avaliando inicialização…" if action is Action.START else "Avaliando encerramento…")
        operation = self.backend.assess_start if action is Action.START else self.backend.assess_stop

        def deliver(value, error):
            try:
                unchanged = self.selected() == resource
            except ValueError:
                unchanged = False
            if generation != self.assessment_generation:
                return
            if not unchanged:
                self.invalidate_assessment()
                return
            self.show_result(value, error)

        if not self.tasks.submit(lambda: operation(resource), deliver):
            self.status.setText("Outra consulta está em andamento.")

    def edit_policy(self):
        if self.tasks.busy:
            return
        try:
            resource = self.selected()
        except ValueError:
            self.show_result(None, "Identificador ou escopo inválido.")
            return
        self.output.clear()
        self.status.setText("Carregando política…")

        def loaded(value, error):
            if error:
                self.show_result(None, error)
                return
            try:
                if self.selected() != resource or not isinstance(value, Policy):
                    self.invalidate_assessment()
                    return
            except ValueError:
                self.invalidate_assessment()
                return
            # TaskController finishes after delivering its result. Defer the
            # modal editor until the shared task slot is free.
            self.pending_policy = (resource, value)

        self.pending_policy = None
        self.tasks.submit(lambda: self.backend.load_policy(resource), loaded)

    def open_pending_policy(self):
        pending = getattr(self, "pending_policy", None)
        if pending is None or self.tasks.busy:
            return
        self.pending_policy = None
        resource, current = pending
        try:
            if self.selected() != resource:
                self.invalidate_assessment()
                return
        except ValueError:
            self.invalidate_assessment()
            return
        dialog = PolicyDialog(resource, current, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            self.status.setText("Edição cancelada.")
            return
        try:
            policy = dialog.policy()
        except ValueError:
            self.show_result(None, "Política inválida.")
            return
        self.launch(lambda: self.backend.update_policy(resource, policy, current))

    def register(self):
        try:
            resource = self.selected()
        except ValueError:
            self.status.setText("Identificador ou escopo inválido.")
            self.output.clear()
            return
        self.launch(lambda: self.backend.register(resource))

    def list_registry(self):
        def operation():
            entries = self.backend.registry().entries
            return "\n".join(f"{e.resource.adapter} | {e.resource.scope.value} | {e.resource.identifier} | "
                             f"{'protegido' if e.policy.protected else 'política local definida'}"
                             for e in entries) or "Nenhum recurso cadastrado."
        self.launch(operation)

    def list_xdg(self):
        def operation():
            inventory = self.backend.autostart()
            header = "Inventário completo" if inventory.complete else "Inventário incompleto"
            return header + "\n" + "\n".join(f"{e.identifier} | {e.eligibility.value} | "
                   f"{'usuário' if e.user_override else 'global'}" for e in inventory.entries)
        self.launch(operation)
