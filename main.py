import sys
import subprocess
import re
import json

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog,
    QTextEdit, QProgressBar
)

from PySide6.QtCore import QThread, Signal


# =========================
# PROJECT MANAGER
# =========================
class ProjectManager:
    def __init__(self):
        self.data = {
            "video": "",
            "audio": "",
            "subtitle": "",
            "preset": "1080p"
        }

    def set(self, key, value):
        self.data[key] = value

    def get(self, key):
        return self.data.get(key)

    def save(self, path):
        with open(path, "w") as f:
            json.dump(self.data, f, indent=4)

    def load(self, path):
        with open(path, "r") as f:
            self.data = json.load(f)


# =========================
# FFmpeg WORKER
# =========================
class FFmpegWorker(QThread):
    log_signal = Signal(str)
    progress_signal = Signal(int)

    def __init__(self, cmd):
        super().__init__()
        self.cmd = cmd
        self.process = None
        self.duration = None

    def run(self):
        self.process = subprocess.Popen(
            self.cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        for line in self.process.stdout:
            self.log_signal.emit(line.strip())

            # duração
            if self.duration is None:
                m = re.search(r"Duration: (\d+):(\d+):(\d+)", line)
                if m:
                    h, m1, s = map(int, m.groups())
                    self.duration = h * 3600 + m1 * 60 + s

            # progresso
            if "time=" in line and self.duration:
                m = re.search(r"time=(\d+):(\d+):(\d+)", line)
                if m:
                    h, m1, s = map(int, m.groups())
                    current = h * 3600 + m1 * 60 + s

                    percent = int((current / self.duration) * 100)
                    self.progress_signal.emit(min(percent, 100))

        self.process.wait()
        self.log_signal.emit("✔ Finalizado")

    def stop(self):
        if self.process:
            self.process.kill()


# =========================
# MAIN APP
# =========================
class KaraokeApp(QMainWindow):
    def __init__(self):
        super().__init__()
        from PySide6.QtGui import QIcon
        import os
        import sys

        if hasattr(sys, "_MEIPASS"):
            base_dir = sys._MEIPASS
        else:
            base_dir = os.path.dirname(__file__)

        icon_path = os.path.join(base_dir, "icone.png")
        self.setWindowIcon(QIcon(icon_path))

        self.setWindowTitle("Karaokê Studio PRO")
        self.setMinimumSize(1000, 650)

        self.video = ""
        self.audio = ""
        self.sub = ""
        self.preset = "1080p"
        self.worker = None

        self.project = ProjectManager()

        # ===== UI =====
        root = QHBoxLayout()

        left = QVBoxLayout()

        title = QLabel("🎬 Karaokê Studio PRO")
        left.addWidget(title)

        # arquivos
        btn_video = QPushButton("Selecionar Vídeo")
        btn_video.clicked.connect(self.load_video)
        left.addWidget(btn_video)

        btn_audio = QPushButton("Selecionar Áudio")
        btn_audio.clicked.connect(self.load_audio)
        left.addWidget(btn_audio)

        btn_sub = QPushButton("Selecionar Legenda")
        btn_sub.clicked.connect(self.load_sub)
        left.addWidget(btn_sub)

        # presets
        left.addWidget(QLabel("🎚 Qualidade"))

        btn_720 = QPushButton("720p")
        btn_720.clicked.connect(lambda: self.set_preset("720p"))
        left.addWidget(btn_720)

        btn_1080 = QPushButton("1080p")
        btn_1080.clicked.connect(lambda: self.set_preset("1080p"))
        left.addWidget(btn_1080)

        btn_4k = QPushButton("4K")
        btn_4k.clicked.connect(lambda: self.set_preset("4k"))
        left.addWidget(btn_4k)

        # projeto
        btn_save = QPushButton("💾 Salvar Projeto")
        btn_save.clicked.connect(self.save_project)
        left.addWidget(btn_save)

        btn_open = QPushButton("📂 Abrir Projeto")
        btn_open.clicked.connect(self.load_project)
        left.addWidget(btn_open)

        # executar
        btn_run = QPushButton("GERAR KARAOKÊ")
        btn_run.clicked.connect(self.run_ffmpeg)
        left.addWidget(btn_run)

        btn_cancel = QPushButton("CANCELAR")
        btn_cancel.clicked.connect(self.cancel)
        left.addWidget(btn_cancel)

        left.addStretch()

        # direita
        right = QVBoxLayout()

        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setFormat("Progresso: %p%")

        self.log = QTextEdit()
        self.log.setReadOnly(True)

        right.addWidget(self.progress)
        right.addWidget(self.log)

        container = QWidget()
        layout = QHBoxLayout()
        layout.addLayout(left, 1)
        layout.addLayout(right, 3)

        container.setLayout(layout)
        self.setCentralWidget(container)

    # =========================
    # PRESET
    # =========================
    def set_preset(self, value):
        self.preset = value
        self.log.append(f"🎚 Preset: {value}")

    # =========================
    # FILES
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
    # PROJECT
    # =========================
    def save_project(self):
        path, _ = QFileDialog.getSaveFileName(self, "Salvar Projeto", "", "Karaoke (*.json)")
        if not path:
            return

        self.project.set("video", self.video)
        self.project.set("audio", self.audio)
        self.project.set("subtitle", self.sub)
        self.project.set("preset", self.preset)

        self.project.save(path)
        self.log.append("💾 Projeto salvo")

    def load_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir Projeto", "", "Karaoke (*.json)")
        if not path:
            return

        self.project.load(path)

        self.video = self.project.get("video")
        self.audio = self.project.get("audio")
        self.sub = self.project.get("subtitle")
        self.preset = self.project.get("preset")

        self.log.append("📂 Projeto carregado")

    # =========================
    # FFmpeg
    # =========================
    def run_ffmpeg(self):
        if not all([self.video, self.audio, self.sub]):
            self.log.append("❌ faltam arquivos")
            return

        if self.preset == "720p":
            scale = "1280:-2"
        elif self.preset == "1080p":
            scale = "1920:-2"
        else:
            scale = "3840:-2"

        cmd = [
            "ffmpeg",
            "-y",
            "-i", self.video,
            "-i", self.audio,
            "-vf", f"scale={scale},ass={self.sub}",
            "-c:v", "libx264",
            "-c:a", "aac",
            "saida_karaoke.mp4"
        ]

        self.progress.setValue(0)
        self.log.append("▶ Iniciando...")

        self.worker = FFmpegWorker(cmd)
        self.worker.log_signal.connect(self.log.append)
        self.worker.progress_signal.connect(self.progress.setValue)
        self.worker.start()

    # =========================
    # CANCEL
    # =========================
    def cancel(self):
        if self.worker:
            self.worker.stop()
            self.log.append("❌ cancelado")


# =========================
# START
# =========================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = KaraokeApp()
    window.show()
    sys.exit(app.exec())
