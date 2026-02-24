from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel,
    QPushButton, QHBoxLayout
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from datetime import datetime
import os


class ExecutionResultDialog(QDialog):

    def __init__(self, issue_key, status, report_path, screenshot_path=None, parent=None):
        super().__init__(parent)

        self.report_path = report_path
        self.screenshot_path = screenshot_path

        self.setWindowTitle("Execution Result")
        self.resize(520, 420)
        self.setMinimumSize(480, 360)

        layout = QVBoxLayout()
        layout.setSpacing(15)

        # ------------------------------------
        # Issue Key
        # ------------------------------------
        issue_label = QLabel(f"Issue: {issue_key}")
        issue_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        issue_label.setStyleSheet(
            "font-size: 15px; font-weight: 600; color: #4cc2ff;"
        )
        layout.addWidget(issue_label)

        # ------------------------------------
        # Timestamp
        # ------------------------------------
        execution_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        time_label = QLabel(f"Executed At: {execution_time}")
        time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        time_label.setStyleSheet("font-size: 13px; color: #bbbbbb;")
        layout.addWidget(time_label)

        # ------------------------------------
        # Status
        # ------------------------------------
        status_label = QLabel()

        if status == 0:
            status_label.setText("TEST PASSED")
            status_label.setStyleSheet(
                "font-size: 18px; font-weight: 600; color: #4caf50;"
            )
        else:
            status_label.setText("TEST FAILED")
            status_label.setStyleSheet(
                "font-size: 18px; font-weight: 600; color: #f44336;"
            )

        status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(status_label)

        layout.addSpacing(10)

        # ------------------------------------
        # Report Link
        # ------------------------------------
        if report_path and os.path.exists(report_path):
            report_label = self._create_link_label(
                "Open HTML Report",
                report_path
            )
            layout.addWidget(report_label)
        else:
            missing_report = QLabel("HTML report not available.")
            missing_report.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(missing_report)

        # ------------------------------------
        # Screenshot Link (if failed)
        # ------------------------------------
        if status != 0 and screenshot_path:
            if os.path.exists(screenshot_path):
                screenshot_label = self._create_link_label(
                    "View Failure Screenshot",
                    screenshot_path
                )
                layout.addWidget(screenshot_label)

        layout.addSpacing(15)

        # ------------------------------------
        # Buttons
        # ------------------------------------
        button_layout = QHBoxLayout()

        open_folder_btn = QPushButton("Open Reports Folder")
        open_folder_btn.setFixedHeight(35)
        open_folder_btn.clicked.connect(self.open_reports_folder)

        close_btn = QPushButton("Close")
        close_btn.setFixedHeight(35)
        close_btn.clicked.connect(self.accept)

        button_layout.addWidget(open_folder_btn)
        button_layout.addWidget(close_btn)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    # ------------------------------------
    # Helper: Create clickable file link
    # ------------------------------------
    def _create_link_label(self, text, path):

        abs_path = os.path.abspath(path)

        label = QLabel(f'<a href="{abs_path}">{text}</a>')
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setOpenExternalLinks(False)

        label.linkActivated.connect(
            lambda _: QDesktopServices.openUrl(
                QUrl.fromLocalFile(abs_path)
            )
        )

        return label

    # ------------------------------------
    # Open Reports Folder
    # ------------------------------------
    def open_reports_folder(self):

        reports_dir = os.path.abspath("reports")

        if os.path.exists(reports_dir):
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(reports_dir)
            )