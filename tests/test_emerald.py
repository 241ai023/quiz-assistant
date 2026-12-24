import os
import tempfile
import unittest
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QListWidget, QStackedWidget, QCheckBox
from app.design import Combo
from app.dialogs import preferences
from app.ui import MainWindow


class EmeraldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = MainWindow()
        self.window.show()
        self.question = "Which is even?\nA. 3\nB. 4\nC. 5\nD. 7"
        self.answer = "Correct Answer: B. 4\n\nExplanation:\nFour is divisible by two."

    def tearDown(self):
        self.window.prepare_for_quit()
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def test_responsive_choices(self):
        w = self.window
        w.display_result(self.question, self.answer)
        self.app.processEvents()
        self.assertEqual(w.question_box.columns, 2)
        self.assertEqual(w.question_box.rows[1].objectName(), "Selected")
        w.resize(535, 550)
        self.app.processEvents()
        self.assertEqual(w.question_box.columns, 1)
        w.display_result("Which is even? A. 3 B. 4 C. 5 D. 7", "B")
        self.assertEqual(len(w.question_box.rows), 4)
        w.display_result("Unstructured content", "B")
        self.assertEqual(w.question_box.stem.text(), "Unstructured content")

    def test_loading_failure_and_clear(self):
        w = self.window
        w.display_result(self.question, "Thinking...")
        self.assertTrue(w.loading.timer.isActive())
        w.display_error("Offline")
        self.assertFalse(w.loading.timer.isActive())
        self.assertEqual(w.answer_box.toPlainText(), "Offline")
        w.clear_display()
        self.assertFalse(w.copy_question.isEnabled())
        self.assertFalse(w.question_box.rows)

    def test_search_and_stats(self):
        w = self.window
        w.apply_theme(True, "#818cf8", 16)
        w.drawer.reveal([(self.question, self.answer), ("Other question", "A")])
        w.drawer.search.setText("DIVISIBLE")
        self.assertEqual(w.drawer.listing.count(), 1)
        w.drawer.chosen.connect(w.display_result)
        w.drawer.open_btn.click()
        self.assertEqual(w.answer_headline.text(), "B. 4")
        w.update_stats(2)
        w.update_stats(0, True)
        self.assertIn("1.00s average", w.stats.text())
        self.assertIn("1 cached", w.stats.text())

    def test_preferences_round_trip(self):
        seen = []

        def change():
            dialog = self.app.activeModalWidget()
            try:
                nav = dialog.findChild(QListWidget)
                stack = dialog.findChild(QStackedWidget)
                for i in range(nav.count()):
                    nav.setCurrentRow(i)
                    seen.append(stack.currentIndex())
                for box in dialog.findChildren(Combo):
                    box.setCurrentIndex(1)
                for check in dialog.findChildren(QCheckBox):
                    check.setChecked(False)
            finally:
                dialog.accept()

        with tempfile.TemporaryDirectory() as temp:
            settings = QSettings(temp + "/preferences.ini", QSettings.Format.IniFormat)
            QTimer.singleShot(0, change)
            self.assertTrue(preferences(settings, SimpleNamespace(model="test", fallback_model="")))
            self.assertEqual(seen, list(range(6)))
            self.assertEqual(settings.value("theme"), "light")
            self.assertEqual(settings.value("corner"), "Bottom left")
            self.assertEqual(settings.value("startup"), "full")
            self.assertEqual(settings.value("retention", type=int), 10)
            self.assertFalse(settings.value("automatic", type=bool))
            self.assertFalse(settings.value("popup_enabled", type=bool))
            settings.sync()
