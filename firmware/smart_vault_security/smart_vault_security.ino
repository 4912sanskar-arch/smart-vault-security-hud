#include <EEPROM.h>
#include <Keypad.h>

const uint8_t TRIG_PIN = 9;
const uint8_t ECHO_PIN = 10;
const uint8_t RED_LED_PIN = 5;
const uint8_t GREEN_LED_PIN = 6;

const byte ROWS = 4;
const byte COLS = 4;
char keys[ROWS][COLS] = {
  {'1', '2', '3', 'A'},
  {'4', '5', '6', 'B'},
  {'7', '8', '9', 'C'},
  {'*', '0', '#', 'D'}
};
byte rowPins[ROWS] = {2, 3, 4, 7};
byte colPins[COLS] = {8, 11, 12, 13};
Keypad keypad = Keypad(makeKeymap(keys), rowPins, colPins, ROWS, COLS);

const char ACCESS_CODE[] = "1234";
const uint8_t ACCESS_CODE_LENGTH = sizeof(ACCESS_CODE) - 1;
const uint8_t ENTRY_BUFFER_SIZE = 8;
const uint8_t EVENT_CAPACITY = 32;
const int EVENT_INDEX_ADDRESS = 0;
const int EVENT_COUNT_ADDRESS = 1;
const int EVENT_DATA_ADDRESS = 4;
const unsigned long SENSOR_INTERVAL_MS = 100;
const unsigned long ALARM_COOLDOWN_MS = 5000;

enum EventCode : uint8_t {
  EVENT_ACCESS_GRANTED = 1,
  EVENT_ACCESS_DENIED = 2,
  EVENT_ARMED = 3,
  EVENT_DISARMED = 4,
  EVENT_LUNGE = 5,
  EVENT_ALARM_ACKNOWLEDGED = 6
};

struct EventRecord {
  uint16_t sequence;
  uint32_t uptime;
  uint16_t distanceTenths;
  uint8_t code;
  uint8_t checksum;
};

char entryBuffer[ENTRY_BUFFER_SIZE];
uint8_t entryLength = 0;
uint8_t eventIndex = 0;
uint8_t eventCount = 0;
uint16_t nextSequence = 0;
char commandBuffer[24];
uint8_t commandLength = 0;
bool commandOverflow = false;
bool armed = true;
bool alarmActive = false;
float previousDistanceCm = -1.0;
float previousVelocityCmPerSecond = 0.0;
unsigned long previousSensorTime = 0;
unsigned long lastLungeTime = 0;

const char *eventName(uint8_t code) {
  switch (code) {
    case EVENT_ACCESS_GRANTED: return "ACCESS_GRANTED";
    case EVENT_ACCESS_DENIED: return "ACCESS_DENIED";
    case EVENT_ARMED: return "ARMED";
    case EVENT_DISARMED: return "DISARMED";
    case EVENT_LUNGE: return "LUNGE";
    case EVENT_ALARM_ACKNOWLEDGED: return "ALARM_ACKNOWLEDGED";
    default: return "UNKNOWN";
  }
}

uint8_t recordChecksum(const EventRecord &record) {
  const uint8_t *bytes = reinterpret_cast<const uint8_t *>(&record);
  uint8_t checksum = 0;
  for (uint8_t i = 0; i < sizeof(EventRecord) - 1; ++i) {
    checksum ^= bytes[i];
  }
  return checksum;
}

bool validRecord(const EventRecord &record) {
  return record.checksum == recordChecksum(record) &&
      record.code >= EVENT_ACCESS_GRANTED &&
      record.code <= EVENT_ALARM_ACKNOWLEDGED;
}

void saveEvent(uint8_t code, float distanceCm) {
  EventRecord record;
  record.sequence = nextSequence;
  record.uptime = millis();
  record.distanceTenths = distanceCm > 0
      ? static_cast<uint16_t>(distanceCm * 10.0)
      : 0;
  record.code = code;
  record.checksum = recordChecksum(record);

  const uint8_t slot = record.sequence % EVENT_CAPACITY;
  const int address = EVENT_DATA_ADDRESS + slot * sizeof(EventRecord);
  EEPROM.put(address, record);
  ++nextSequence;
  eventIndex = nextSequence % EVENT_CAPACITY;
  if (eventCount < EVENT_CAPACITY) {
    ++eventCount;
  }
  EEPROM.update(EVENT_INDEX_ADDRESS, eventIndex);
  EEPROM.update(EVENT_COUNT_ADDRESS, eventCount);

  Serial.print(F("EVT,"));
  Serial.print(record.uptime);
  Serial.print(',');
  Serial.print(eventName(code));
  Serial.print(',');
  Serial.println(distanceCm > 0 ? static_cast<int>(distanceCm) : 0);
}

void printStatus() {
  Serial.print(F("STAT,ARMED,"));
  Serial.print(armed ? 1 : 0);
  Serial.print(F(",ALARM,"));
  Serial.print(alarmActive ? 1 : 0);
  Serial.print(F(",DIST,"));
  Serial.println(previousDistanceCm > 0
      ? static_cast<int>(previousDistanceCm)
      : 0);
}

void printLog() {
  Serial.print(F("LOG_BEGIN,"));
  Serial.println(eventCount);
  EventRecord records[EVENT_CAPACITY];
  uint8_t recordCount = 0;
  for (uint8_t slot = 0; slot < EVENT_CAPACITY; ++slot) {
    EventRecord record;
    EEPROM.get(EVENT_DATA_ADDRESS + slot * sizeof(EventRecord), record);
    if (!validRecord(record)) {
      continue;
    }
    records[recordCount++] = record;
  }
  for (uint8_t i = 1; i < recordCount; ++i) {
    const EventRecord current = records[i];
    const uint16_t currentAge = nextSequence - current.sequence;
    int8_t position = i - 1;
    while (position >= 0 &&
           static_cast<uint16_t>(nextSequence - records[position].sequence) >
               currentAge) {
      records[position + 1] = records[position];
      --position;
    }
    records[position + 1] = current;
  }
  for (uint8_t i = 0; i < recordCount; ++i) {
    const EventRecord &record = records[i];
    Serial.print(F("LOG,"));
    Serial.print(record.uptime);
    Serial.print(',');
    Serial.print(eventName(record.code));
    Serial.print(',');
    Serial.println(record.distanceTenths / 10);
  }
  Serial.println(F("LOG_END"));
}

void loadEventLog() {
  bool foundRecord = false;
  uint16_t newestSequence = 0;
  uint8_t validCount = 0;
  for (uint8_t slot = 0; slot < EVENT_CAPACITY; ++slot) {
    EventRecord record;
    EEPROM.get(EVENT_DATA_ADDRESS + slot * sizeof(EventRecord), record);
    if (!validRecord(record)) {
      continue;
    }
    ++validCount;
    if (!foundRecord ||
        static_cast<int16_t>(record.sequence - newestSequence) > 0) {
      newestSequence = record.sequence;
      foundRecord = true;
    }
  }
  nextSequence = foundRecord ? newestSequence + 1 : 0;
  eventIndex = nextSequence % EVENT_CAPACITY;
  eventCount = validCount;
  EEPROM.update(EVENT_INDEX_ADDRESS, eventIndex);
  EEPROM.update(EVENT_COUNT_ADDRESS, eventCount);
}

void setArmed(bool value) {
  if (armed == value) {
    return;
  }
  armed = value;
  saveEvent(armed ? EVENT_ARMED : EVENT_DISARMED, previousDistanceCm);
  printStatus();
}

void acknowledgeAlarm() {
  if (!alarmActive) {
    return;
  }
  alarmActive = false;
  saveEvent(EVENT_ALARM_ACKNOWLEDGED, previousDistanceCm);
  printStatus();
}

void processSerialCommand() {
  if (commandOverflow) {
    Serial.println(F("ERR,COMMAND_TOO_LONG"));
  } else if (strcmp(commandBuffer, "ARM") == 0) {
    setArmed(true);
  } else if (strcmp(commandBuffer, "DISARM") == 0) {
    setArmed(false);
  } else if (strcmp(commandBuffer, "ACK") == 0) {
    acknowledgeAlarm();
  } else if (strcmp(commandBuffer, "STATUS") == 0) {
    printStatus();
  } else if (strcmp(commandBuffer, "LOG") == 0) {
    printLog();
  } else if (commandLength > 0) {
    Serial.println(F("ERR,UNKNOWN_COMMAND"));
  }
  commandLength = 0;
  commandOverflow = false;
}

void pollSerial() {
  while (Serial.available() > 0) {
    const char incoming = static_cast<char>(Serial.read());
    if (incoming == '\n' || incoming == '\r') {
      if (commandLength > 0 || commandOverflow) {
        commandBuffer[commandLength] = '\0';
        processSerialCommand();
      }
    } else if (!commandOverflow) {
      if (commandLength < sizeof(commandBuffer) - 1) {
        commandBuffer[commandLength++] = incoming;
      } else {
        commandOverflow = true;
      }
    }
  }
}

void processKeypad() {
  const char key = keypad.getKey();
  if (!key) {
    return;
  }
  if (key == '*') {
    entryLength = 0;
    entryBuffer[0] = '\0';
    return;
  }
  if (key == '#') {
    entryBuffer[entryLength] = '\0';
    if (entryLength == ACCESS_CODE_LENGTH &&
        strcmp(entryBuffer, ACCESS_CODE) == 0) {
      saveEvent(EVENT_ACCESS_GRANTED, previousDistanceCm);
      acknowledgeAlarm();
      setArmed(!armed);
    } else {
      saveEvent(EVENT_ACCESS_DENIED, previousDistanceCm);
    }
    entryLength = 0;
    entryBuffer[0] = '\0';
    return;
  }
  if (key >= '0' && key <= '9' && entryLength < ACCESS_CODE_LENGTH) {
    entryBuffer[entryLength++] = key;
  }
}

float measureDistanceCm() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  const unsigned long duration = pulseIn(ECHO_PIN, HIGH, 25000UL);
  if (duration == 0) {
    return -1.0;
  }
  return duration * 0.0343 / 2.0;
}

void updateSensor() {
  const unsigned long now = millis();
  if (now - previousSensorTime < SENSOR_INTERVAL_MS) {
    return;
  }
  const unsigned long elapsedMs = now - previousSensorTime;
  previousSensorTime = now;
  const float distanceCm = measureDistanceCm();
  if (distanceCm <= 0 || distanceCm > 400) {
    return;
  }

  if (previousDistanceCm > 0 && elapsedMs > 0) {
    const float velocity = (distanceCm - previousDistanceCm) * 1000.0 / elapsedMs;
    const float acceleration =
        (velocity - previousVelocityCmPerSecond) * 1000.0 / elapsedMs;
    if (armed && distanceCm < 150.0 && velocity < -120.0 &&
        acceleration < -250.0 &&
        (lastLungeTime == 0 || now - lastLungeTime > ALARM_COOLDOWN_MS)) {
      alarmActive = true;
      lastLungeTime = now;
      saveEvent(EVENT_LUNGE, distanceCm);
      printStatus();
    }
    previousVelocityCmPerSecond = velocity;
  }
  previousDistanceCm = distanceCm;
}

void updateLeds() {
  digitalWrite(GREEN_LED_PIN, armed ? HIGH : LOW);
  if (alarmActive) {
    const uint8_t brightness = (millis() / 120) % 2 ? 0 : 255;
    analogWrite(RED_LED_PIN, brightness);
  } else {
    analogWrite(RED_LED_PIN, 0);
  }
}

void setup() {
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(RED_LED_PIN, OUTPUT);
  pinMode(GREEN_LED_PIN, OUTPUT);
  digitalWrite(TRIG_PIN, LOW);
  Serial.begin(9600);

  loadEventLog();

  Serial.println(F("READY,SMART_VAULT,1"));
  printStatus();
}

void loop() {
  pollSerial();
  processKeypad();
  updateSensor();
  updateLeds();
}
