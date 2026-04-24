import sys
import subprocess
import re

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog,
    QTextEdit, QProgressBar
)

from PySide6.QtCore import QThread, Signal


# =========================
# WORKER FFmpeg (SEGURO)
# =========================
class FFmpegWorker(QThread):
    log_signal = Signal(str)
    progress_signal = Signal(int)

    def __init__(self, cmd):
        super().__init__()
        self.cmd = cmd
        self.process = None
        self.running = True

    def run(self):
        import subprocess

        self.process = subprocess.Popen(
            self.cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        for line in self.process.stdout:
            if not self.running:
                break

            line = line.strip()
            self.log_signal.emit(line)

        self.process.stdout.close()
        self.process.wait()

        self.log_signal.emit("✔ Processo finalizado")

    def stop(self):
        self.running = False
        if self.process:
            self.process.kill()


# =========================
# APP PRINCIPAL
# =========================
class KaraokeApp(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Karaokê Studio PRO")
        self.setMinimumSize(900, 600)

        self.video = ""
        self.audio = ""
        self.sub = ""

        self.worker = None

        # ===== layout =====
        root = QHBoxLayout()

        # painel esquerdo
        left = QVBoxLayout()

        title = QLabel("Karaokê Studio PRO")
        left.addWidget(title)

        btn_video = QPushButton("Selecionar Vídeo")
        btn_video.clicked.connect(self.load_video)
        left.addWidget(btn_video)

        btn_audio = QPushButton("Selecionar Áudio")
        btn_audio.clicked.connect(self.load_audio)
        left.addWidget(btn_audio)

        btn_sub = QPushButton("Selecionar Legenda")
        btn_sub.clicked.connect(self.load_sub)
        left.addWidget(btn_sub)

        btn_run = QPushButton("GERAR KARAOKÊ")
        btn_run.clicked.connect(self.run_ffmpeg)
        left.addWidget(btn_run)

        btn_cancel = QPushButton("CANCELAR")
        btn_cancel.clicked.connect(self.cancel)
        left.addWidget(btn_cancel)

        # painel direito
        right = QVBoxLayout()

        self.progress = QProgressBar()
        self.progress.setValue(0)

        self.log = QTextEdit()
        self.log.setReadOnly(True)

        right.addWidget(self.progress)
        right.addWidget(self.log)

        # container
        container = QWidget()
        layout = QHBoxLayout()
        layout.addLayout(left, 1)
        layout.addLayout(right, 2)

        container.setLayout(layout)
        self.setCentralWidget(container)

    # =========================
    # FILE PICKERS
    # =========================
    def load_video(self):
        self.video, _ = QFileDialog.getOpenFileName(self, "Vídeo")
        self.log.append(f"Vídeo: {self.video}")

    def load_audio(self):
        self.audio, _ = QFileDialog.getOpenFileName(self, "Áudio")
        self.log.append(f"Áudio: {self.audio}")

    def load_sub(self):
        self.sub, _ = QFileDialog.getOpenFileName(self, "Legenda")
        self.log.append(f"Legenda: {self.sub}")

    # =========================
    # FFmpeg START
    # =========================
    def run_ffmpeg(self):
        if not all([self.video, self.audio, self.sub]):
            self.log.append("❌ Faltam arquivos")
            return

        cmd = [
            "ffmpeg",
            "-y",
            "-i", self.video,
            "-i", self.audio,
            "-vf", f"ass={self.sub}",
            "-c:v", "libx264",
            "-c:a", "aac",
            "saida_karaoke.mp4"
        ]

        self.log.append("▶ Iniciando render...")
        self.progress.setValue(0)

        self.worker = FFmpegWorker(cmd)
        self.worker.log_signal.connect(self.log.append)
        self.worker.start()

    # =========================
    # CANCEL
    # =========================
    def cancel(self):
        if self.worker:
            self.worker.stop()
            self.log.append("❌ Cancelado")


# =========================
# MAIN
# =========================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = KaraokeApp()
    window.show()
    sys.exit(app.exec())
