# Microcontroller-Based Smart Vault Security System with Real-Time Surveillance HUD

![Arduino](https://img.shields.io/badge/Arduino-Uno_R3-00979D?logo=arduino&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-LBPH_Biometrics-5C3EE8?logo=opencv&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

A project design for a dual-layer vault security system combining embedded sensing, intrusion detection, and non-volatile event logging on an **Arduino Uno** with a planned **1280×720 Python surveillance HUD**, offline **OpenCV LBPH face recognition**, procedural audio, and evidence capture.

Built as a First-Year Engineering Mini Project for **Fundamentals of Electronics Engineering (FXE — SH111)** at **PVG's College of Engineering, Technology Management, Pune**.

> **Implementation status:** This repository currently contains the project specification and setup scaffold. The Arduino sketch, Python HUD source, and Wokwi simulation files still need to be added; the feature descriptions below specify the intended implementation and are not a claim that those source files are already present.

## System Architecture

```text
[HC-SR04 Ultrasonic Sensor] ──┐
                              ├──► [Arduino Uno (FSM + DSP + EEPROM)] ──► [PWM Red & Green LEDs]
[4x4 Matrix Keypad] ──────────┘                   ▲
                                                  │ USB Serial (9600 baud)
                                                  ▼
                 [Python Command Center: 1280×720 HUD + OpenCV LBPH Face Recognition
                  + Procedural Vault Foley/Siren Audio + 112 WPM Voice + Evidence Capture]
```

## Planned Features

### Embedded Layer (Arduino Uno)

- **Five-state finite state machine:** `DISARMED` → `EXIT_DELAY` (3s) → `ARMED` → `ENTRY_DELAY` (10s) → `LOCKDOWN` (4.5s latching red-alert strobe).
- **Filtering and kinematic lunge detection:** Polls the HC-SR04 at 70 ms intervals through a 3-sample median filter and computes approach velocity (`v = Δd / Δt`). Slow entry under 25 cm starts the entry countdown; rapid approaches over 70 cm/s within 50 cm trigger immediate lockdown.
- **Asymmetric security model:** A hand held within 2–10 cm for 2.5 seconds arms touchlessly; disarming while armed is restricted to the physical keypad.
- **Multi-tier keypad access:** `ABCD` master PIN; `DCBA` silent duress PIN; `2580` single-use guest PIN; `*` clears the buffer; `###` triggers manual lockdown.
- **Brute-force protection:** Three invalid PIN attempts trigger lockdown and exponential keypad lockout (15s → 30s → 60s → 120s).
- **EEPROM event log:** Persists breach counts, duress alerts, master PIN, and the most recent eight security events across power cycles.

### Surveillance HUD Layer (Python + OpenCV)

- **1280×720 command dashboard:** Intended to show ultrasonic radar, approach velocity, keypad state, security-state banners, entry countdown, and telemetry log, with telemetry polling at 4 Hz.
- **Offline face recognition:** Haar cascades and OpenCV LBPH for owner enrollment and stranger identification. Enrollment is planned on the `E` key.
- **Procedural audio:** Planned mechanical key clicks, lock/unlock effects, countdown ticks, siren, and 112 WPM voice prompts.
- **Evidence capture:** Planned timestamped breach and duress snapshots under `intruder_captures/`.

## Hardware Components & Pin Mapping

| Component | Specification | Arduino Uno Pin |
| --- | --- | --- |
| Arduino Uno R3 | ATmega328P, 5V, 1 KB EEPROM | USB-B to host laptop (`9600 baud`) |
| HC-SR04 ultrasonic sensor | 5V, 2–400 cm range, 40 kHz | `VCC → 5V`, `GND → GND`, `Trig → D7`, `Echo → D8` |
| 4×4 matrix keypad | 16-key tactile PCB module | Rows 1–4 → `D9, D10, D11, D12`; columns 1–4 → `A0, A1, A2, A3` |
| Red status LED | 5mm LED + `220 Ω` resistor | Anode → `~D5` (PWM), cathode → GND |
| Green status LED | 5mm LED + `220 Ω` resistor | Anode → `~D6` (PWM), cathode → GND |

## Setup

### Python environment

The HUD entry point is planned at `hud/vault_command_center.py`. Once its implementation is added, install dependencies and run it with:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python hud/vault_command_center.py
```

The described audio implementation uses macOS `afplay` and `say`; Windows/Linux audio support will require adapting those calls.

### Arduino firmware

The planned sketch path is `firmware/smart_vault_uno/smart_vault_uno.ino`. Install the `Keypad` library by Mark Stanley and Alexander Brevig in Arduino IDE, select **Arduino Uno**, and upload the sketch once it is added. Close the Serial Monitor before starting a Python serial connection.

## Planned HUD Controls

| Key | Action |
| --- | --- |
| `E` | Enroll owner face (planned 25 samples in 3 seconds) |
| `F` | Toggle fullscreen command monitor |
| `S` | Take manual timestamped snapshot |
| `B` | Dump Arduino EEPROM black-box log |
| `O` | Open `intruder_captures/` |
| `Q` / `Esc` | Exit and stop audio |

## Planned Arduino Serial Commands (`9600 baud`)

- `STATUS` — live state, filtered distance, approach velocity, and duress flag.
- `BLACKBOX` — print the eight-event EEPROM log.
- `SETPIN:XXXX` — update the four-character master PIN while disarmed.
- `RESETGUEST` — re-enable the one-time `2580` guest token.
- `CLEARLOG` — clear EEPROM counters and event history.
- `KEYTEST` — toggle raw keypad diagnostics.
- `PANIC` — trigger immediate lockdown.

## Wokwi Simulation

The simulation scaffold is planned under `simulation/`. Its `diagram.json` should model the components and pin mapping above; `platformio.ini` and `wokwi.toml` can be used for a PlatformIO/Wokwi workflow. To connect a Wokwi virtual Arduino to the HUD, configure the RFC2217 bridge on port `4000` and point pyserial at `rfc2217://localhost:4000`.

## Privacy Notes

The `.gitignore` excludes `intruder_captures/`, the trained face model, generated audio, Python caches, and build outputs. Do not commit biometric data or captured webcam images.

## Team & Credits

- **Course:** Fundamentals of Electronics Engineering (FXE — SH111), AY 2026–27 (Sem-1)
- **Institution:** PVG's College of Engineering, Technology Management, Pune-09
- **Project Guide:** `[Name of Project Guide]`
- **Team Members:**
  - Sanskar Ganesh Pawar (`J-30`)
  - `[Teammate 2 Name]` (`[Roll No. 2]`)
  - `[Teammate 3 Name]` (`[Roll No. 3]`)
  - `[Teammate 4 Name]` (`[Roll No. 4]`)
  - `[Teammate 5 Name]` (`[Roll No. 5]`)

## License

This project is licensed under the MIT License; see [`LICENSE`](LICENSE).
