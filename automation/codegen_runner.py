# recorder/codegen_runner.py

import subprocess
import sys
from PyQt6.QtCore import QThread, pyqtSignal


class CodegenWorker(QThread):
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, url, output_file):
        super().__init__()
        self.url = url
        self.output_file = output_file
        self._process = None
        self._is_running = True

    def run(self):
        try:
            self._process = subprocess.Popen([
                sys.executable,
                "-m",
                "playwright",
                "codegen",
                self.url,
                "--target", "python",
                "-o", self.output_file
            ])

            while self._process.poll() is None:
                if not self._is_running:
                    self._process.terminate()
                    return

            if self._process.returncode != 0:
                self.error.emit("Playwright failed to record.")
                return

            self.finished.emit(self.output_file)

        except Exception as e:
            self.error.emit(str(e))

    def stop(self):
        self._is_running = False