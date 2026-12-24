import unittest,tempfile,json,base64
from pathlib import Path
from unittest.mock import patch
from voice_studio import VoiceStudio
# Minimal PCM WAV test fixture (silence), not a delivered audio or cloned voice.
WAV=base64.b64decode("UklGRiYAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQIAAAAAAA==")
class TestVoiceStudio(unittest.TestCase):
    def test_requires_authorization_before_request(self):
        with patch.object(VoiceStudio,"request") as req:
            with self.assertRaises(ValueError):VoiceStudio().speak("Bonjour","v","omnivoice")
            req.assert_not_called()
    def test_local_speech_request(self):
        with patch.object(VoiceStudio,"request",return_value=WAV) as req:
            self.assertEqual(VoiceStudio().speak("Bonjour","v","omnivoice",True),WAV)
            self.assertEqual(req.call_args.args[0],"/v1/audio/speech")
            self.assertEqual(req.call_args.args[1]["language"],"fr")
    def test_profiles_and_batch(self):
        phones=json.dumps({"voices":[{"type":"profile","voice_id":"v","name":"Profil autorisé"},{"type":"builtin","voice_id":"x","name":"Autre"}]}).encode()
        with tempfile.TemporaryDirectory() as d,patch.object(VoiceStudio,"request",side_effect=[phones,WAV,WAV]):
            f=VoiceStudio().batch(["A","B"],"v","omnivoice",Path(d),True)
            m=json.loads((f/"manifest.json").read_text())
            self.assertEqual(m["status"],"completed");self.assertEqual(len(m["tracks"]),2)
            self.assertEqual((f/"0001.wav").read_bytes(),WAV)
    def test_reject_invalid_audio(self):
        with patch.object(VoiceStudio,"request",return_value=b"not audio"):
            with self.assertRaises(ValueError):VoiceStudio().speak("Bonjour","v","omnivoice",True)
if __name__=="__main__":unittest.main()
