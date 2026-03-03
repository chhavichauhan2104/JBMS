from PyQt6.QtCore import QThread, pyqtSignal
from services.jira_service import JiraService
from core.config_manager import load_config


class BugCreationWorker(QThread):
    finished = pyqtSignal(str, str)  # issue_key, error_message

    def __init__(self, project_key, summary):
        super().__init__()
        self.project_key = project_key
        self.summary = summary

    def run(self):
        try:
            config = load_config()
            jira = JiraService(config["base_url"])

            issue_key = jira.create_bug(self.project_key, self.summary)

            if issue_key:
                self.finished.emit(issue_key, "")
            else:
                self.finished.emit("", "Bug creation failed.")

        except Exception as e:
            self.finished.emit("", str(e))