"""Tkinter command center for the Smart Vault Security System."""

import argparse
import base64
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

import cv2

from .audio import AlertAudio, VoiceAnnouncer
from .face_recognition import OfflineFaceRecognizer
from .serial_bridge import FirmwareMessage, SerialBridge


class SecurityHud(tk.Tk):
    def __init__(self, camera_index: int, evidence_dir: Path, port: str = "") -> None:
        super().__init__()
        self.title("Smart Vault Security HUD")
        self.geometry("1280x720")
        self.minsize(1000, 620)
        self.configure(background="#101820")
        self.evidence_dir = evidence_dir
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.serial = SerialBridge()
        self.audio = AlertAudio()
        self.voice = VoiceAnnouncer()
        self.recognizer = OfflineFaceRecognizer(Path("faces"))
        self.camera = cv2.VideoCapture(camera_index)
        self.current_frame = None
        self.video_image = None
        self.armed = True
        self.alarm_active = False

        self._build_layout(port)
        if not self.camera.isOpened():
            self._log("Camera unavailable; connect a camera and restart.")
        if self.recognizer.model is None:
            self._log("LBPH model unavailable; add labeled images under faces/<name>/.")
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.after(20, self._update)
        if port.strip():
            self.after_idle(self._toggle_connection)

    def _build_layout(self, port: str) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#101820")
        style.configure("TLabel", background="#101820", foreground="#e7edf2")
        style.configure("TButton", padding=7)
        style.configure("Title.TLabel", font=("Arial", 16, "bold"), foreground="#45d6a5")

        header = ttk.Frame(self, padding=(14, 10))
        header.pack(fill="x")
        ttk.Label(header, text="SMART VAULT  /  LIVE COMMAND CENTER", style="Title.TLabel").pack(side="left")
        self.state_label = ttk.Label(header, text="ARMED  •  ALARM CLEAR", font=("Arial", 12, "bold"))
        self.state_label.pack(side="right")

        content = ttk.Frame(self, padding=(12, 4, 12, 12))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)
        self.video_label = tk.Label(
            content, text="Waiting for camera…", background="#05090c",
            foreground="#8ba0ad", font=("Arial", 18), anchor="center"
        )
        self.video_label.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        panel = ttk.Frame(content, width=300)
        panel.grid(row=0, column=1, sticky="ns")
        panel.grid_propagate(False)
        ttk.Label(panel, text="CONTROLLER", style="Title.TLabel").pack(anchor="w", pady=(2, 8))

        connection = ttk.Frame(panel)
        connection.pack(fill="x")
        self.port_entry = ttk.Entry(connection)
        self.port_entry.insert(0, port)
        self.port_entry.pack(side="left", fill="x", expand=True)
        self.connect_button = ttk.Button(connection, text="Connect", command=self._toggle_connection)
        self.connect_button.pack(side="left", padx=(6, 0))
        self.connection_label = ttk.Label(panel, text="Serial disconnected")
        self.connection_label.pack(anchor="w", pady=(6, 10))

        buttons = ttk.Frame(panel)
        buttons.pack(fill="x")
        for label, command in (
            ("Arm", "ARM"), ("Disarm", "DISARM"),
            ("Acknowledge alarm", "ACK"), ("Read EEPROM log", "LOG"),
            ("Refresh status", "STATUS")
        ):
            ttk.Button(buttons, text=label, command=lambda cmd=command: self._send(cmd)).pack(
                fill="x", pady=2
            )

        ttk.Label(panel, text="EVENTS", style="Title.TLabel").pack(anchor="w", pady=(14, 6))
        log_frame = ttk.Frame(panel)
        log_frame.pack(fill="both", expand=True)
        self.event_log = tk.Text(
            log_frame, width=34, height=20, background="#17242d",
            foreground="#d8e2e8", insertbackground="white", wrap="word",
            state="disabled", font=("Consolas", 9)
        )
        scrollbar = ttk.Scrollbar(log_frame, command=self.event_log.yview)
        self.event_log.configure(yscrollcommand=scrollbar.set)
        self.event_log.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        ttk.Label(panel, text="Evidence saved locally to the evidence/ folder.").pack(
            anchor="w", pady=(8, 0)
        )

    def _log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.event_log.configure(state="normal")
        self.event_log.insert("end", f"[{timestamp}] {message}\n")
        self.event_log.see("end")
        self.event_log.configure(state="disabled")

    def _toggle_connection(self) -> None:
        if self.serial.connected:
            self.serial.disconnect()
            self.connect_button.configure(text="Connect")
            self.connection_label.configure(text="Serial disconnected")
            self._log("Controller disconnected")
            return
        port = self.port_entry.get().strip()
        if not port:
            messagebox.showwarning("Serial connection", "Enter an Arduino serial port first.")
            return
        try:
            self.serial.connect(port)
        except (OSError, ValueError, ImportError) as error:
            messagebox.showerror("Serial connection", str(error))
            return
        self.connect_button.configure(text="Disconnect")
        self.connection_label.configure(text=f"Connected: {port} @ 9600 baud")
        self._log(f"Connected to controller on {port}")
        self.after(1800, lambda: self._send("STATUS"))

    def _send(self, command: str) -> None:
        try:
            self.serial.send(command)
            self._log(f"Command sent: {command}")
        except (RuntimeError, ValueError, OSError) as error:
            self._log(str(error))

    def _handle_message(self, message: FirmwareMessage) -> None:
        if message.kind in {"EVT", "LOG"}:
            _, event_name, distance = message.fields
            suffix = f" ({distance} cm)" if int(distance) else ""
            self._log(f"{event_name.replace('_', ' ')}{suffix}")
            if message.kind == "EVT" and event_name in {"LUNGE", "ACCESS_DENIED"}:
                self._save_evidence(event_name)
                self.audio.play()
                if event_name == "LUNGE":
                    self.voice.announce("Vault intrusion detected")
            elif message.kind == "EVT" and event_name == "ACCESS_GRANTED":
                self.audio.play_vault()
        elif message.kind == "STAT":
            fields = message.fields
            self.armed = fields[1] == "1"
            self.alarm_active = fields[3] == "1"
            state = "ARMED" if self.armed else "DISARMED"
            alarm = "ALARM ACTIVE" if self.alarm_active else "ALARM CLEAR"
            self.state_label.configure(text=f"{state}  •  {alarm}")
        elif message.kind == "ERR":
            self._log(f"Controller error: {message.fields[0]}")

    def _save_evidence(self, event_name: str) -> None:
        if self.current_frame is None:
            self._log("Evidence unavailable: no camera frame.")
            return
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        target = self.evidence_dir / f"{stamp}_{event_name.lower()}.jpg"
        if cv2.imwrite(str(target), self.current_frame):
            self._log(f"Evidence captured: {target.name}")
        else:
            self._log("Evidence capture failed.")

    def _show_frame(self, frame) -> None:
        height, width = frame.shape[:2]
        scale = min(900 / width, 540 / height)
        resized = cv2.resize(frame, (int(width * scale), int(height * scale)))
        success, encoded = cv2.imencode(".png", resized)
        if not success:
            return
        self.video_image = tk.PhotoImage(data=base64.b64encode(encoded).decode("ascii"))
        self.video_label.configure(image=self.video_image, text="")

    def _update(self) -> None:
        if self.camera.isOpened():
            success, frame = self.camera.read()
            if success:
                self.current_frame = frame.copy()
                for x, y, width, height, name, confidence in self.recognizer.recognize(frame):
                    color = (69, 214, 165) if name != "Unknown" else (55, 120, 255)
                    cv2.rectangle(frame, (x, y), (x + width, y + height), color, 2)
                    cv2.putText(
                        frame, name, (x, max(y - 8, 18)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2
                    )
                self._show_frame(frame)

        if self.serial.connected:
            try:
                for message in self.serial.read_messages():
                    self._handle_message(message)
            except OSError as error:
                self.connect_button.configure(text="Connect")
                self.connection_label.configure(text="Serial disconnected")
                self._log(f"Serial connection lost: {error}")
        self.after(30, self._update)

    def _close(self) -> None:
        self.serial.disconnect()
        self.camera.release()
        self.voice.close()
        self.destroy()


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart Vault live security HUD")
    parser.add_argument("--port", default="", help="Arduino serial port (for example COM3 or /dev/ttyACM0)")
    parser.add_argument("--camera", type=int, default=0, help="OpenCV camera index")
    parser.add_argument("--evidence-dir", type=Path, default=Path("evidence"))
    args = parser.parse_args()
    SecurityHud(args.camera, args.evidence_dir, args.port).mainloop()


if __name__ == "__main__":
    main()
