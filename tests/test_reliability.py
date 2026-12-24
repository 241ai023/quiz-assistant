import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication
from app.ai_client import GeminiClient, InvalidAnswer, RequestManager
from app.clipboard import ClipboardWatcher


class ReliabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        with patch.dict(os.environ, GEMINI_API_KEY="offline"), patch("app.ai_client.genai.Client"):
            self.client = GeminiClient()

    def test_invalid_choice_never_cached(self):
        source = "What is 3 squared?\nA. 6\nB. 9"
        with patch.object(self.client, "_call_model", side_effect=['{"answer":"E"}', '{"answer":"B"}']):
            with self.assertRaises(InvalidAnswer):
                self.client.solve(source, "option_only")
            self.assertEqual(self.client.solve(source, "option_only"), (source, "B"))

    def test_image_transcription_and_empty_reply(self):
        with patch.object(self.client, "_call_model", side_effect=[
            '{"question":"Unreadable","answer":""}',
            '{"question":"Which is even?\\nA. 1\\nB. 2","answer":"B"}',
        ]):
            with self.assertRaises(InvalidAnswer):
                self.client.solve(b"png", "option_only")
            self.assertEqual(self.client.solve(b"png", "option_only")[1], "B")

    def test_wrapped_stem_and_numbered_options(self):
        watcher = ClipboardWatcher()
        received = []
        watcher.question_detected.connect(received.append)
        watcher.clipboard = Mock()
        watcher.clipboard.text.return_value = "A train goes at 60 km/h.\nDistance in 9 s?\n1. 120 m\n2. 150 m"
        watcher._process_clipboard()
        self.assertEqual(received, ["A train goes at 60 km/h.\nDistance in 9 s?\nA. 120 m\nB. 150 m"])
        self.assertEqual(watcher._prepare_mcq("1. What is 15% of 240?\n1. 30\n2. 36"),
                         "What is 15% of 240?\nA. 30\nB. 36")
        watcher.deleteLater()

    def test_latest_request_wins(self):
        self.client.solve = Mock(side_effect=lambda source, mode: (source, "A"))
        manager = RequestManager(self.client)
        loop = QEventLoop()
        seen = []
        manager.answered.connect(lambda q, a, m: (seen.append(q), loop.quit()))
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(loop.quit)
        timer.start(3000)
        for source in ("first", "skipped", "latest", "latest"):
            manager.submit(source, "option_only")
        loop.exec()
        self.assertEqual(seen, ["latest"])
        self.assertEqual([c.args[0] for c in self.client.solve.call_args_list], ["first", "latest"])
        manager.shutdown()
