# Microcontroller-Based Smart Vault Security System with Real-Time Surveillance HUD

![Arduino](https://img.shields.io/badge/Arduino-Uno_R3-00979D?logo=arduino&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-LBPH_Biometrics-5C3EE8?logo=opencv&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

A dual-layer smart room and vault security system combining real-time embedded sensing, kinematic intrusion detection, and non-volatile black-box logging on an **Arduino Uno** with a **1280×720 Python Surveillance HUD** featuring offline **OpenCV LBPH face recognition**, procedural vault foley audio, and automated evidence capture.

Built as a First-Year Engineering Mini Project for **Fundamentals of Electronics Engineering (FXE — SH111)** at **PVG's College of Engineering, Technology Management, Pune**.

---

## System Architecture

```text
[HC-SR04 Ultrasonic Sensor] ──┐
                              ├──► [Arduino Uno (FSM + DSP + EEPROM)] ──► [PWM Red & Green LEDs]
[4x4 Matrix Keypad] ──────────┘                   ▲
                                                  │ USB Serial (9600 baud)
                                                  ▼
                 [Python Command Center: 1280×720 HUD + OpenCV LBPH Face Recognition
                  + Procedural Vault Foley/Siren Audio + 112 WPM Voice + Evidence Capture]
