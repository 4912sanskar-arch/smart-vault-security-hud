# Microcontroller-Based Smart Vault Security System with Real-Time Surveillance HUD

![Arduino](https://img.shields.io/badge/Arduino-Uno_R3-00979D?logo=arduino&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python)
![OpenCV](https://img.shields.io/badge/OpenCV-LBPH_Biometrics-5C3EE8?logo=opencv)
![License](https://img.shields.io/badge/License-MIT-green)

A demonstration security system combining Arduino sensing, keypad access, kinematic approach detection and EEPROM event logging with a 1280×720 Python surveillance HUD. The desktop application provides offline OpenCV LBPH face recognition, procedural alarm audio, 112-WPM voice announcements, serial controls and local evidence capture.

## System architecture

```text
[HC-SR04 ultrasonic sensor] ──┐
                               ├──► [Arduino Uno: sensing + FSM + EEPROM] ──► [Red/green LEDs]
[4×4 matrix keypad] ───────────┘                      ▲
                                                     │ USB serial, 9600 baud
                                                     ▼
             [Python HUD: camera + LBPH + alarm audio + voice + evidence]
```

## Hardware

| Component | Arduino Uno connection |
| --- | --- |
| HC-SR04 TRIG | D9 |
| HC-SR04 ECHO | D10 |
| Red alarm LED (use a 220 Ω series resistor) | D5 (PWM) |
| Green armed-state LED (use a 220 Ω series resistor) | D6 (PWM) |
| Keypad rows R1–R4 | D2, D3, D4, D7 |
| Keypad columns C1–C4 | D8, D11, D12, D13 |
| HC-SR04 VCC / GND, LEDs, keypad | 5 V / GND / listed pins |

Use the Arduino IDE Library Manager to install the **Keypad** library. Open and upload [`firmware/smart_vault_security/smart_vault_security.ino`](firmware/smart_vault_security/smart_vault_security.ino). The sketch starts armed and communicates over USB serial at 9600 baud. The default demonstration keypad code is `1234`; replace `ACCESS_CODE` in the sketch before deployment.

The distance sensor raises a lunge event when a nearby target approaches with both high closing speed and acceleration. Thresholds are set in the firmware and should be tuned for the sensor placement and room. EEPROM retains the most recent 32 events in a ring buffer.

The serial commands are newline-terminated `ARM`, `DISARM`, `ACK`, `STATUS`, and `LOG`. Firmware messages use comma-separated `EVT`, `STAT`, and `LOG` records.

## Python command center

Python 3.10+ and a camera are required. Install the packages from the repository root:

```bash
python -m pip install -r requirements.txt
```

The HUD uses Python's Tk GUI toolkit. On Debian or Ubuntu, install it with `sudo apt install python3-tk` if it is not already available. On Linux, pyttsx3 may also require a local speech engine such as `espeak-ng`.

Prepare face data as one folder per person, containing one or more face images:

```text
faces/
  person_one/
    front.jpg
    side.png
  person_two/
    front.jpg
```

The HUD trains an LBPH model locally from those folders when it starts; no face data is uploaded or included in this repository. Empty or absent training folders leave face recognition unavailable, but the HUD and camera can still run. LBPH functionality requires the `opencv-contrib-python` package.

Start the application and optionally provide the Arduino port:

```bash
python -m command_center.main
python -m command_center.main --port /dev/ttyACM0
python -m command_center.main --port COM3 --camera 0
```

On Linux, the serial port may instead be `/dev/ttyUSB0`; on macOS, use the device name shown by the operating system. The HUD can connect or disconnect from the controller, arm/disarm the system, acknowledge an alarm and read the EEPROM log. Intrusion and denied-access events save a timestamped camera frame under `evidence/`. Pygame generates a vault-mechanism effect for granted access and a siren for security events; pyttsx3 is configured for 112 words per minute. Audio outputs gracefully remain unavailable if the local backend cannot initialize.

## Tests

Run the focused Python tests from the repository root:

```bash
python -m unittest discover -s tests -v
```

## Safety and privacy

This is an educational prototype, **not a certified vault lock or life-safety system**. The LEDs are indicators only; the project does not actuate a physical lock, and the demonstration code is hard-coded in firmware. Do not rely on it to protect people or valuables without a professionally designed, independently tested access-control system. Camera frames and face images remain on the local machine; control access to the `faces/` and `evidence/` folders and follow applicable consent and retention requirements.
