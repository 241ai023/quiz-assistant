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

    def test_ignores_standalone_questions_and_prose(self):
        self.assertFalse(self.watcher._looks_like_quiz_question("What is the capital of India?"))
        self.assertFalse(
            self.watcher._looks_like_quiz_question("What is the largest planet in our solar system?")
        )
        self.assertFalse(
            self.watcher._looks_like_quiz_question(
                "What is the capital of India?\nPlease give a brief explanation."
            )
        )
        prose = (
            "Python is a high-level programming language.\n"
            "It emphasizes code readability with significant indentation.\n"
            "Its language constructs help programmers write clear code.\n"
            "Python is dynamically typed and garbage-collected."
        )
        self.assertFalse(self.watcher._looks_like_quiz_question(prose))

    def test_accepts_five_option_labeled_mcqs_multiline_and_inline(self):
        five_opt_multiline = (
            "Which planet has the most prominent ring system?\n"
            "A. Mars\nB. Venus\nC. Saturn\nD. Mercury\nE. Neptune"
        )
        five_opt_inline = (
            "Which Python type is immutable? A. List B. Dict C. Tuple D. Set E. Bytearray"
        )
        self.assertEqual(self.watcher._prepare_mcq(five_opt_multiline), five_opt_multiline)
        self.assertEqual(self.watcher._prepare_mcq(five_opt_inline), five_opt_inline)

    def test_auto_labels_five_unlabeled_options_in_order(self):
        unlabeled = (
            "What is the capital of India?\n"
            "Mumbai\n"
            "New Delhi\n"
            "Kolkata\n"
            "Chennai\n"
            "Hyderabad"
        )
        expected = (
            "What is the capital of India?\n"
            "A. Mumbai\n"
            "B. New Delhi\n"
            "C. Kolkata\n"
            "D. Chennai\n"
            "E. Hyderabad"
        )
        self.assertEqual(self.watcher._prepare_mcq(unlabeled), expected)

        unlabeled_no_qmark = (
            "The largest planet in the solar system is\n"
            "Mercury\n"
            "Venus\n"
            "Earth\n"
            "Mars\n"
            "Jupiter"
        )
        expected_no_qmark = (
            "The largest planet in the solar system is\n"
            "A. Mercury\n"
            "B. Venus\n"
            "C. Earth\n"
            "D. Mars\n"
            "E. Jupiter"
        )
        self.assertEqual(self.watcher._prepare_mcq(unlabeled_no_qmark), expected_no_qmark)

    def test_auto_labels_numbered_and_bulleted_five_options(self):
        numbered = (
            "Which SQL clause filters grouped records?\n"
            "1. WHERE\n2. ORDER BY\n3. GROUP BY\n4. HAVING\n5. SELECT"
        )
        expected = (
            "Which SQL clause filters grouped records?\n"
            "A. WHERE\nB. ORDER BY\nC. GROUP BY\nD. HAVING\nE. SELECT"
        )
        self.assertEqual(self.watcher._prepare_mcq(numbered), expected)

    def test_ignore_text_prevents_retrigger(self):
        self.watcher.ignore_text("  B. Paris  ")
        self.assertEqual(self.watcher._last_text, "B. Paris")


if __name__ == "__main__":
    unittest.main()
