"""Optional Qt Widgets shell. No service queries or mutations on startup."""
import argparse
import sys

PAGES = (
    ("Visão geral", "Central de Coisinhas", "Gerenciamento local de recursos Linux."),
    ("Recursos", "Recursos", "Consultas e cadastro serão integrados nesta seção."),
    ("Perfis", "Perfis", "Configurações desejadas de recursos."),
    ("Snapshots", "Snapshots", "Registros locais de estados observados."),
    ("Revisão", "Revisão editorial", "Inspeção de contratos."),
    ("Diagnósticos", "Diagnósticos", "Métricas e logs sob demanda."),
)
THEMES = ("light", "dark", "native")


def create_window():
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPalette
    from PySide6.QtWidgets import (
        QApplication, QComboBox, QHBoxLayout, QLabel, QListWidget,
        QMainWindow, QStackedWidget, QVBoxLayout, QWidget,
    )

    from .gui_tasks import TaskController
    from .gui_resources import ResourcePage
    from .gui_documents import DocumentPage
    from .gui_diagnostics import DiagnosticsPage
    from .gui_review import ReviewPage

    class Window(QMainWindow):
        def closeEvent(self, event):
            if self.tasks.busy:
                self.statusBar().showMessage('Aguarde a conclusão da consulta para fechar.')
                event.ignore()
            else:
                super().closeEvent(event)

    app = QApplication.instance()
    if app is None:
        raise RuntimeError("QApplication required")
    native_palette = QPalette(app.palette())
    window = Window()
    window.tasks = TaskController(window)
    window.setWindowTitle("Central de Coisinhas")
    window.resize(900, 600)
    window.setMinimumSize(520, 360)
    body = QWidget()
    layout = QVBoxLayout(body)
    header = QHBoxLayout()
    heading = QLabel("Central de Coisinhas")
    font = heading.font()
    font.setPointSize(18)
    font.setBold(True)
    heading.setFont(font)
    header.addWidget(heading, 1)
    theme_label = QLabel("Tema:")
    theme = QComboBox()
    theme.addItem("Padrão claro", "light")
    theme.addItem("Padrão escuro", "dark")
    theme.addItem("Nativo", "native")
    theme_label.setBuddy(theme)
    header.addWidget(theme_label)
    header.addWidget(theme)
    layout.addLayout(header)
    content = QHBoxLayout()
    navigation = QListWidget()
    navigation.setAccessibleName("Navegação")
    navigation.setMaximumWidth(190)
    stack = QStackedWidget()
    for label, title, description in PAGES:
        navigation.addItem(label)
        if label == 'Recursos':
            window.resource_page = ResourcePage(window.tasks)
            stack.addWidget(window.resource_page)
            continue
        if label in ("Perfis", "Snapshots"):
            kind = "profile" if label == "Perfis" else "snapshot"
            document_page = DocumentPage(window.tasks, kind)
            setattr(window, kind + "_page", document_page)
            stack.addWidget(document_page)
            continue
        if label == 'Revisão':
            window.review_page = ReviewPage(window.tasks)
            stack.addWidget(window.review_page)
            continue
        if label == 'Diagnósticos':
            window.diagnostics_page = DiagnosticsPage(window.tasks)
            stack.addWidget(window.diagnostics_page)
            continue
        page = QWidget()
        page_layout = QVBoxLayout(page)
        name = QLabel(title)
        font = name.font()
        font.setPointSize(16)
        font.setBold(True)
        name.setFont(font)
        page_layout.addWidget(name)
        message = QLabel(description)
        message.setWordWrap(True)
        page_layout.addWidget(message)
        pending = QLabel("Interface em desenvolvimento. Operações reais indisponíveis.")
        pending.setWordWrap(True)
        page_layout.addWidget(pending)
        page_layout.addStretch()
        stack.addWidget(page)
    navigation.currentRowChanged.connect(stack.setCurrentIndex)
    navigation.setCurrentRow(0)
    content.addWidget(navigation)
    content.addWidget(stack, 1)
    layout.addLayout(content, 1)
    window.setCentralWidget(body)

    def apply_theme(index):
        if theme.itemData(index) == "native":
            app.setPalette(native_palette)
            window.setStyleSheet("")
            return
        palette = QPalette(native_palette)
        roles = {
            QPalette.ColorRole.Window: "#161122",
            QPalette.ColorRole.WindowText: "#f3dffb",
            QPalette.ColorRole.Base: "#251a36",
            QPalette.ColorRole.AlternateBase: "#302141",
            QPalette.ColorRole.Text: "#f3dffb",
            QPalette.ColorRole.Button: "#302141",
            QPalette.ColorRole.ButtonText: "#f3dffb",
            QPalette.ColorRole.Highlight: "#7739b8",
            QPalette.ColorRole.HighlightedText: "#ffffff",
            QPalette.ColorRole.ToolTipBase: "#251a36",
            QPalette.ColorRole.ToolTipText: "#f3dffb",
            QPalette.ColorRole.Link: "#f472b6",
        }
        light = theme.itemData(index) == "light"
        if light:
            roles.update({
                QPalette.ColorRole.Window: "#f8f3fc",
                QPalette.ColorRole.WindowText: "#302141",
                QPalette.ColorRole.Base: "#ffffff",
                QPalette.ColorRole.AlternateBase: "#efe4f7",
                QPalette.ColorRole.Text: "#302141",
                QPalette.ColorRole.Button: "#efe4f7",
                QPalette.ColorRole.ButtonText: "#302141",
                QPalette.ColorRole.Highlight: "#7739b8",
                QPalette.ColorRole.ToolTipBase: "#ffffff",
                QPalette.ColorRole.ToolTipText: "#302141",
                QPalette.ColorRole.Link: "#a21caf",
            })
        for role, color in roles.items():
            palette.setColor(role, QColor(color))
        for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText,
                     QPalette.ColorRole.ButtonText):
            palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#756580" if light else "#a99bb9"))
        app.setPalette(palette)
        window.setStyleSheet("QListWidget::item { padding: 9px; }"
                             "QListWidget::item:selected { background: #7739b8; color: white; }"
                             "QComboBox { border: 1px solid #a855f7; padding: 4px; }")

    theme.currentIndexChanged.connect(apply_theme)
    theme.setCurrentIndex(THEMES.index("dark"))
    window.navigation = navigation
    window.pages = stack
    window.theme_selector = theme
    return window


def main(argv=None):
    parser = argparse.ArgumentParser(description="Central de Coisinhas GUI")
    parser.add_argument("--theme", choices=THEMES, default="dark")
    args = parser.parse_args(argv)
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("GUI opcional: instale PySide6-Essentials no ambiente Python.", file=sys.stderr)
        return 1
    app = QApplication([sys.argv[0]])
    window = create_window()
    window.theme_selector.setCurrentIndex(THEMES.index(args.theme))
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
