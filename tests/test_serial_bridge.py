import unittest

from command_center.serial_bridge import SerialBridge, parse_message


class ParseMessageTests(unittest.TestCase):
    def test_parses_event(self):
        message = parse_message("EVT,1234,LUNGE,57\r\n")
        self.assertEqual(message.kind, "EVT")
        self.assertEqual(message.fields, ("1234", "LUNGE", "57"))

    def test_parses_status(self):
        message = parse_message("STAT,ARMED,1,ALARM,0,DIST,42")
        self.assertEqual(message.kind, "STAT")
        self.assertEqual(message.fields[1], "1")

    def test_rejects_malformed_or_out_of_range_messages(self):
        self.assertIsNone(parse_message("EVT,not-a-time,LUNGE,20"))
        self.assertIsNone(parse_message("EVT,123,LUNGE,401"))
        self.assertIsNone(parse_message("STAT,ARMED,2,ALARM,0,DIST,42"))
        self.assertIsNone(parse_message("X" * 161))
        self.assertIsNone(parse_message("UNRECOGNIZED,command"))

    def test_parses_eeprom_log_frames(self):
        self.assertEqual(parse_message("LOG_BEGIN,32").fields, ("32",))
        self.assertEqual(parse_message("LOG_END").kind, "LOG_END")


class SerialBufferTests(unittest.TestCase):
    def test_waits_for_a_complete_fragmented_line(self):
        class FakeSerial:
            is_open = True

            def __init__(self):
                self.chunks = [b"EVT,1234,LUN", b"GE,57\n"]

            def read(self, size):
                return self.chunks.pop(0) if self.chunks else b""

        bridge = SerialBridge()
        bridge.connection = FakeSerial()
        self.assertEqual(bridge.read_messages(), [])
        messages = bridge.read_messages()
        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0].fields, ("1234", "LUNGE", "57"))


if __name__ == "__main__":
    unittest.main()
