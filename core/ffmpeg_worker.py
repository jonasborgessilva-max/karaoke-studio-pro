import subprocess
from PySide6.QtCore import QThread, Signal


class FFmpegWorker(QThread):
    log_signal = Signal(str)
    progress_signal = Signal(int)

    def __init__(self, cmd):
        super().__init__()
        self.cmd = cmd
        self.process = None
        self.running = True

    def run(self):
        self.process = subprocess.Popen(
            self.cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )

        for line in self.process.stdout:
            if not self.running:
                break
            self.log_signal.emit(line.strip())

        self.process.wait()
        self.log_signal.emit("✔ Finalizado")

    def stop(self):
        self.running = False
        if self.process:
            self.process.kill()
