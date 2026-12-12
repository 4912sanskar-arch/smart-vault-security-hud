import io
import unittest
import wave

from command_center.audio import make_siren_wav, make_vault_foley_wav


class SirenWavTests(unittest.TestCase):
    def test_generates_mono_16_bit_waveform(self):
        with wave.open(io.BytesIO(make_siren_wav(0.1)), "rb") as wav_file:
            self.assertEqual(wav_file.getnchannels(), 1)
            self.assertEqual(wav_file.getsampwidth(), 2)
            self.assertEqual(wav_file.getframerate(), 22050)
            self.assertGreater(wav_file.getnframes(), 0)


class VaultFoleyTests(unittest.TestCase):
    def test_generates_mechanical_sound_effect(self):
        with wave.open(io.BytesIO(make_vault_foley_wav(0.2)), "rb") as wav_file:
            self.assertEqual(wav_file.getnchannels(), 1)
            self.assertEqual(wav_file.getsampwidth(), 2)
            self.assertGreater(wav_file.getnframes(), 0)


if __name__ == "__main__":
    unittest.main()
