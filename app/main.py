from __future__ import annotations
import os, sys, traceback
from PyQt5 import QtWidgets, QtCore
from .utils import RemixSettings
from .remix import remix_video

class Worker(QtCore.QThread):
    log = QtCore.pyqtSignal(str)
    done = QtCore.pyqtSignal(str)
    fail = QtCore.pyqtSignal(str)

    def __init__(self, video_path: str, audio_path: str | None, out_path: str, settings: RemixSettings):
        super().__init__()
        self.video_path = video_path
        self.audio_path = audio_path
        self.out_path = out_path
        self.settings = settings

    def run(self):
        try:
            self.log.emit("Starting remix...")
            path = remix_video(self.video_path, self.out_path, self.settings, audio_path=self.audio_path)
            self.done.emit(path)
        except Exception as e:
            tb = traceback.format_exc()
            self.fail.emit(f"{e}\n{tb}")

class MainWindow(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Nostalgia Crazy Video Remix Generator")
        self.resize(800, 520)

        # Inputs
        self.video_edit = QtWidgets.QLineEdit()
        self.video_btn = QtWidgets.QPushButton("Browse Video")
        self.audio_edit = QtWidgets.QLineEdit()
        self.audio_btn = QtWidgets.QPushButton("Browse Optional Music")
        self.out_edit = QtWidgets.QLineEdit()
        self.out_btn = QtWidgets.QPushButton("Save As...")

        # Controls
        self.seed_spin = QtWidgets.QSpinBox(); self.seed_spin.setRange(-1, 2_000_000); self.seed_spin.setValue(-1)
        self.chaos_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal); self.chaos_slider.setRange(0, 100); self.chaos_slider.setValue(60)
        self.fps_spin = QtWidgets.QSpinBox(); self.fps_spin.setRange(12, 90); self.fps_spin.setValue(30)
        self.scale_spin = QtWidgets.QDoubleSpinBox(); self.scale_spin.setRange(0.25, 2.0); self.scale_spin.setSingleStep(0.05); self.scale_spin.setValue(1.0)
        self.dur_spin = QtWidgets.QDoubleSpinBox(); self.dur_spin.setRange(0.0, 600.0); self.dur_spin.setDecimals(1); self.dur_spin.setValue(0.0)
        self.crt_check = QtWidgets.QCheckBox("CRT Scanlines"); self.crt_check.setChecked(True)
        self.vhs_check = QtWidgets.QCheckBox("VHS Noise"); self.vhs_check.setChecked(True)
        self.rgb_check = QtWidgets.QCheckBox("RGB Split"); self.rgb_check.setChecked(True)
        self.text_check = QtWidgets.QCheckBox("Text Overlay"); self.text_check.setChecked(True)
        self.title_edit = QtWidgets.QLineEdit("Nostalgia Remix")
        self.timestamp_check = QtWidgets.QCheckBox("Show Timestamp"); self.timestamp_check.setChecked(True)

        self.go_btn = QtWidgets.QPushButton("Generate Remix")
        self.progress = QtWidgets.QProgressBar(); self.progress.setRange(0, 0); self.progress.setVisible(False)
        self.log_box = QtWidgets.QPlainTextEdit(); self.log_box.setReadOnly(True)

        # Layout
        grid = QtWidgets.QGridLayout(self)
        r = 0
        grid.addWidget(QtWidgets.QLabel("Input Video:"), r, 0); grid.addWidget(self.video_edit, r, 1); grid.addWidget(self.video_btn, r, 2); r+=1
        grid.addWidget(QtWidgets.QLabel("Music (optional):"), r, 0); grid.addWidget(self.audio_edit, r, 1); grid.addWidget(self.audio_btn, r, 2); r+=1
        grid.addWidget(QtWidgets.QLabel("Output File:"), r, 0); grid.addWidget(self.out_edit, r, 1); grid.addWidget(self.out_btn, r, 2); r+=1

        grid.addWidget(QtWidgets.QLabel("Seed (-1=random):"), r, 0); grid.addWidget(self.seed_spin, r, 1); r+=1
        grid.addWidget(QtWidgets.QLabel("Chaos:"), r, 0); grid.addWidget(self.chaos_slider, r, 1); r+=1
        grid.addWidget(QtWidgets.QLabel("Target FPS:"), r, 0); grid.addWidget(self.fps_spin, r, 1); r+=1
        grid.addWidget(QtWidgets.QLabel("Scale:"), r, 0); grid.addWidget(self.scale_spin, r, 1); r+=1
        grid.addWidget(QtWidgets.QLabel("Duration Limit (0=full):"), r, 0); grid.addWidget(self.dur_spin, r, 1); r+=1

        grid.addWidget(self.crt_check, r, 0); grid.addWidget(self.vhs_check, r, 1); grid.addWidget(self.rgb_check, r, 2); r+=1
        grid.addWidget(self.text_check, r, 0); grid.addWidget(QtWidgets.QLabel("Title:"), r, 1); grid.addWidget(self.title_edit, r, 2); r+=1
        grid.addWidget(self.timestamp_check, r, 0); r+=1

        grid.addWidget(self.go_btn, r, 0, 1, 3); r+=1
        grid.addWidget(self.progress, r, 0, 1, 3); r+=1
        grid.addWidget(self.log_box, r, 0, 1, 3); r+=1

        # Signals
        self.video_btn.clicked.connect(self.pick_video)
        self.audio_btn.clicked.connect(self.pick_audio)
        self.out_btn.clicked.connect(self.pick_out)
        self.go_btn.clicked.connect(self.run_job)
        self.worker: Worker | None = None

        self.log("Ready. Make sure FFmpeg is installed.")

    def log(self, msg: str):
        self.log_box.appendPlainText(msg)

    def pick_video(self):
        p, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Select input video", "", "Video Files (*.mp4 *.mov *.mkv *.avi);;All Files (*)")
        if p:
            self.video_edit.setText(p)
            # default output next to input
            base, _ext = os.path.splitext(p)
            self.out_edit.setText(base + "_nostalgia.mp4")

    def pick_audio(self):
        p, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Select background music (optional)", "", "Audio Files (*.mp3 *.wav *.aac *.m4a);;All Files (*)")
        if p:
            self.audio_edit.setText(p)

    def pick_out(self):
        p, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Choose output file", self.out_edit.text() or "", "MP4 Video (*.mp4)")
        if p:
            if not p.lower().endswith(".mp4"):
                p += ".mp4"
            self.out_edit.setText(p)

    def run_job(self):
        video = self.video_edit.text().strip()
        out = self.out_edit.text().strip()
        if not video or not os.path.exists(video):
            self.log("Please select a valid input video."); return
        if not out:
            self.log("Please choose an output path."); return

        audio = self.audio_edit.text().strip() or None
        chaos = self.chaos_slider.value() / 100.0
        seed_val = self.seed_spin.value()
        seed = None if seed_val < 0 else int(seed_val)
        settings = RemixSettings(
            duration_limit=(self.dur_spin.value() or None),
            chaos=chaos,
            seed=seed,
            target_fps=self.fps_spin.value(),
            scale=self.scale_spin.value(),
            enable_crt=self.crt_check.isChecked(),
            enable_vhs=self.vhs_check.isChecked(),
            enable_rgb_split=self.rgb_check.isChecked(),
            enable_text_overlay=self.text_check.isChecked(),
            title_text=self.title_edit.text().strip() or "Nostalgia Remix",
            add_timestamp=self.timestamp_check.isChecked(),
        )

        self.worker = Worker(video, audio, out, settings)
        self.worker.log.connect(self.log)
        self.worker.done.connect(self.on_done)
        self.worker.fail.connect(self.on_fail)
        self.progress.setVisible(True)
        self.go_btn.setEnabled(False)
        self.worker.start()

    def on_done(self, path: str):
        self.progress.setVisible(False)
        self.go_btn.setEnabled(True)
        self.log(f"Done! Saved to: {path}")

    def on_fail(self, msg: str):
        self.progress.setVisible(False)
        self.go_btn.setEnabled(True)
        self.log("FAILED:\n" + msg)

def main():
    app = QtWidgets.QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
