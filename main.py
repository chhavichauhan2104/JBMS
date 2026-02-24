import sys
import traceback

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon

from ui.login_window import LoginWindow


def main():
    app = QApplication(sys.argv)

    app.setApplicationName("JBMS")
    app.setOrganizationName("Chhavi")

    app.setWindowIcon(QIcon("assets/app_icon.png"))

    app.setStyleSheet("""
        QWidget {
            background-color: #121212;
            color: #e0e0e0;
            font-size: 13px;
        }

        QMessageBox {
            background-color: #121212;
        }
    """)

    try:
        window = LoginWindow()
        window.show()
        sys.exit(app.exec())

    except Exception as e:
        error_msg = traceback.format_exc()

        QMessageBox.critical(
            None,
            "Fatal Error",
            f"Application failed to start:\n\n{str(e)}"
        )

        print(error_msg)
        sys.exit(1)


if __name__ == "__main__":
    main()