"""On-demand diagnostics with session-only baseline."""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QPlainTextEdit, QLineEdit, QComboBox, QSpinBox)
from .core import Resource, Scope
from .metrics import sample, compare
from .diagnostics import unit_memory, unit_logs, MAX_LINES


def mib(value):
    return f"{value / 1024**2:.2f} MiB"


class DiagnosticBackend:
    def sample(self):
        return sample()

    def memory(self, resource):
        result = unit_memory(resource)
        if result.bytes_used is None:
            return "Memória indisponível: " + result.reason
        return "Memória do cgroup: " + mib(result.bytes_used)

    def logs(self, resource, lines):
        result = unit_logs(resource, lines)
        if not result.available:
            return "Logs indisponíveis: " + result.reason
        return "Entradas visíveis do boot atual (acesso pode ser parcial):\n" + (
            "\n".join(result.lines) or "Nenhuma entrada visível.")


def describe_sample(value):
    memory = value.memory
    return (f"RAM total: {mib(memory.total)}\n"
            f"RAM disponível: {mib(memory.available)}\n"
            f"Swap total: {mib(memory.swap_total)}\n"
            f"Swap ocupada: {mib(memory.swap_used)}")


def describe_comparison(before, after):
    result = compare(before, after)
    return (describe_sample(after) + f"\n\nIntervalo: {result.elapsed:.2f} s\n"
            f"Variação RAM disponível: {result.available_change / 1024**2:+.2f} MiB\n"
            f"Variação swap ocupada: {result.swap_used_change / 1024**2:+.2f} MiB\n"
            f"CPU ociosa no intervalo: {result.cpu_idle_percent:.1f}%\n"
            f"CPU iowait no intervalo: {result.cpu_iowait_percent:.1f}%\n"
            f"Swap entrada: {result.swap_in_bytes_per_second / 1024:.2f} KiB/s\n"
            f"Swap saída: {result.swap_out_bytes_per_second / 1024:.2f} KiB/s\n"
            "Diferenças observadas não demonstram causalidade.")


class DiagnosticsPage(QWidget):
    def __init__(self, tasks, backend=None):
        super().__init__()
        self.tasks = tasks
        self.backend = backend if backend is not None else DiagnosticBackend()
        self.baseline = None
        self.controls = []
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Diagnósticos"))
        row = QHBoxLayout()
        self.button(row, "Consultar sistema", self.current)
        self.button(row, "Registrar referência", self.reference)
        self.compare_button = self.button(row, "Comparar", self.comparison)
        self.clear_button = self.button(row, "Limpar referência", self.clear_reference)
        layout.addLayout(row)
        self.baseline_label = QLabel("Sem referência nesta sessão.")
        layout.addWidget(self.baseline_label)
        row = QHBoxLayout()
        self.identifier = QLineEdit()
        self.identifier.setPlaceholderText("example.service")
        self.identifier.setAccessibleName("Unidade systemd")
        self.scope = QComboBox()
        self.scope.addItem("Usuário", "user")
        self.scope.addItem("Sistema", "system")
        self.lines = QSpinBox()
        self.lines.setRange(1, MAX_LINES)
        self.lines.setValue(50)
        self.lines.setAccessibleName("Quantidade de linhas")
        for widget in (self.identifier, self.scope, self.lines):
            row.addWidget(widget)
            self.controls.append(widget)
        layout.addLayout(row)
        row = QHBoxLayout()
        self.button(row, "Memória da unidade", self.memory)
        self.button(row, "Consultar logs", self.logs)
        layout.addLayout(row)
        self.status = QLabel("Somente leitura, sob demanda. Logs podem conter dados sensíveis.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output, 1)
        tasks.busy_changed.connect(self.set_busy)
        self.set_busy(False)

    def button(self, row, text, callback):
        button = QPushButton(text)
        button.clicked.connect(callback)
        row.addWidget(button)
        self.controls.append(button)
        return button

    def set_busy(self, busy):
        for control in self.controls:
            control.setEnabled(not busy)
        self.compare_button.setEnabled(not busy and self.baseline is not None)
        self.clear_button.setEnabled(not busy and self.baseline is not None)

    def launch(self, operation, callback=None):
        if self.tasks.busy:
            return
        self.output.clear()
        self.status.setText("Consultando…")
        self.tasks.submit(operation, callback or self.result)

    def result(self, value, error):
        self.status.setText(error or "Consulta concluída.")
        self.output.setPlainText("" if error else str(value))

    def current(self):
        self.launch(lambda: describe_sample(self.backend.sample()))

    def reference(self):
        self.launch(self.backend.sample, self.reference_result)

    def reference_result(self, value, error):
        if error:
            self.result(None, error)
            return
        self.baseline = value
        self.baseline_label.setText("Referência registrada nesta sessão.")
        self.result(describe_sample(value), "")

    def clear_reference(self):
        self.baseline = None
        self.baseline_label.setText("Sem referência nesta sessão.")
        self.output.clear()
        self.set_busy(self.tasks.busy)

    def comparison(self):
        before = self.baseline
        if before is not None:
            self.launch(lambda: describe_comparison(before, self.backend.sample()))

    def selected(self):
        resource = Resource("systemd", Scope(self.scope.currentData()), self.identifier.text().strip())
        if not resource.identifier.endswith((".service", ".socket")) or resource.identifier.endswith(("@.service", "@.socket")):
            raise ValueError("Invalid unit")
        return resource

    def query_unit(self, logs=False):
        try:
            resource = self.selected()
        except ValueError:
            self.result(None, "Identificador de unidade inválido.")
            return
        lines = self.lines.value()
        self.launch(lambda: self.backend.logs(resource, lines) if logs else self.backend.memory(resource))

    def memory(self):
        self.query_unit()

    def logs(self):
        self.query_unit(True)
