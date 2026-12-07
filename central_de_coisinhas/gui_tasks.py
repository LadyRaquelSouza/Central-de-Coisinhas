"""Single on-demand task per window, with GUI-thread delivery."""
from PySide6.QtCore import QObject, QThread, Signal, Slot


class Task(QThread):
    result = Signal(object, str)

    def __init__(self, operation, parent=None):
        super().__init__(parent)
        self.operation = operation

    def run(self):
        try:
            value = self.operation()
        except Exception:
            self.result.emit(None, "Consulta ou configuração indisponível.")
        else:
            self.result.emit(value, "")


class TaskController(QObject):
    busy_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.task = None
        self.callback = None

    @property
    def busy(self):
        return self.task is not None

    def submit(self, operation, callback):
        if self.busy:
            return False
        self.callback = callback
        self.task = Task(operation, self)
        self.task.result.connect(self.deliver)
        self.task.finished.connect(self.finish)
        self.busy_changed.emit(True)
        self.task.start()
        return True

    @Slot(object, str)
    def deliver(self, value, error):
        self.callback(value, error)

    @Slot()
    def finish(self):
        task = self.task
        self.task = None
        self.callback = None
        task.deleteLater()
        self.busy_changed.emit(False)
