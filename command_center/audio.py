"""Procedural alarm audio and optional 112-WPM voice announcements."""

from io import BytesIO
import math
import queue
import struct
import threading
import wave


def make_siren_wav(duration: float = 1.4) -> bytes:
    sample_rate = 22050
    sample_count = int(sample_rate * duration)
    frames = bytearray()
    phase = 0.0
    for index in range(sample_count):
        position = index / sample_rate
        frequency = 650 + 550 * (0.5 + 0.5 * math.sin(2 * math.pi * 1.2 * position))
        phase += 2 * math.pi * frequency / sample_rate
        sample = int(11000 * math.sin(phase))
        frames.extend(struct.pack("<h", sample))
    output = BytesIO()
    with wave.open(output, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(frames)
    return output.getvalue()


def make_vault_foley_wav(duration: float = 1.8) -> bytes:
    sample_rate = 22050
    sample_count = int(sample_rate * duration)
    frames = bytearray()
    phase = 0.0
    for index in range(sample_count):
        position = index / sample_rate
        motor_time = position - 0.18
        motor = 0.0
        if 0 <= motor_time <= 1.1:
            phase = 2 * math.pi * (75 * motor_time + 35 * motor_time**2)
            motor = 3700 * math.sin(phase) * (0.65 + 0.35 * math.sin(2 * math.pi * 8 * motor_time))

        clicks = 0.0
        for click_time in (0.08, 0.42, 0.88, 1.34):
            elapsed = position - click_time
            if 0 <= elapsed <= 0.12:
                envelope = math.exp(-elapsed * 28)
                clicks += envelope * (
                    3300 * math.sin(2 * math.pi * 1150 * elapsed)
                    + 1300 * math.sin(2 * math.pi * 2350 * elapsed)
                )

        thud_time = position - 1.42
        thud = 0.0
        if thud_time >= 0:
            envelope = math.exp(-thud_time * 7)
            thud = envelope * (
                5200 * math.sin(2 * math.pi * 82 * thud_time)
                + 1800 * math.sin(2 * math.pi * 164 * thud_time)
            )
        sample = max(-32767, min(32767, int(motor + clicks + thud)))
        frames.extend(struct.pack("<h", sample))

    output = BytesIO()
    with wave.open(output, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(frames)
    return output.getvalue()


class AlertAudio:
    def __init__(self) -> None:
        self.siren = None
        self.vault = None
        try:
            import pygame

            pygame.mixer.init()
            self.siren = pygame.mixer.Sound(file=BytesIO(make_siren_wav()))
            self.vault = pygame.mixer.Sound(file=BytesIO(make_vault_foley_wav()))
        except Exception:
            self.siren = None
            self.vault = None

    def play(self) -> bool:
        if self.siren is None:
            return False
        self.siren.play()
        return True

    def play_vault(self) -> bool:
        if self.vault is None:
            return False
        self.vault.play()
        return True


class VoiceAnnouncer:
    def __init__(self) -> None:
        self.messages: queue.Queue[str | None] = queue.Queue()
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()

    def announce(self, message: str) -> None:
        self.messages.put(message)

    def close(self) -> None:
        self.messages.put(None)

    def _run(self) -> None:
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.setProperty("rate", 112)
        except Exception:
            return
        while True:
            message = self.messages.get()
            if message is None:
                return
            try:
                engine.say(message)
                engine.runAndWait()
            except Exception:
                continue
