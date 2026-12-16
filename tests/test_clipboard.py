import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from app.clipboard import ClipboardWatcher


class TestClipboardWatcher(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.watcher = ClipboardWatcher()

    def test_clean_text_strips_blank_lines_and_whitespace(self):
        raw = "  What is 2 + 2?  \n\n  A. 3 \n  B. 4  \n"
        self.assertEqual(self.watcher._clean_text(raw), "What is 2 + 2?\nA. 3\nB. 4")

    def test_filters_short_long_and_urls(self):
        self.assertFalse(self.watcher._looks_like_quiz_question("Too short?"))
        self.assertFalse(self.watcher._looks_like_quiz_question("x" * 2501))
        self.assertFalse(self.watcher._looks_like_quiz_question("HTTPS://example.com/some/long/path"))

    def test_accepts_mcq_multiline_and_question_mark(self):
        mcq = "Capital of France?\nA. Berlin\nB. Paris"
        multiline = "Choose the capital of France\nBerlin\nParis"
        question = "What is the largest planet in our solar system?"

        self.assertTrue(self.watcher._looks_like_quiz_question(mcq))
        self.assertTrue(self.watcher._looks_like_quiz_question(multiline))
        self.assertTrue(self.watcher._looks_like_quiz_question(question))

    def test_ignore_text_prevents_retrigger(self):
        self.watcher.ignore_text("  B. Paris  ")
        self.assertEqual(self.watcher._last_text, "B. Paris")


if __name__ == "__main__":
    unittest.main()
