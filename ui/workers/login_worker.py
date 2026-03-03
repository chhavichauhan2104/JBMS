from PyQt6.QtCore import QThread, pyqtSignal
from services.jira_service import JiraService


class LoginWorker(QThread):
    """Background thread that validates Jira credentials."""

    finished = pyqtSignal(bool)

    def __init__(self, base_url, username, password):
        super().__init__()
        self.base_url = base_url
        self.username = username
        self.password = password

    def run(self):
        jira = JiraService(self.base_url, self.username, self.password)
        self.finished.emit(jira.validate_login())
