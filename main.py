"""Aegis — AI Assistant Launcher."""

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication

from aegis_config import AegisConfig
from aegis_core import AegisCore
from aegis_ui import AegisUI


def main():
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))

    config = AegisConfig()
    ui = AegisUI(config.data)
    core = AegisCore(config, ui)

    ui.show()
    core.start()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
