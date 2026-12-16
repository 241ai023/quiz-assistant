import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from app.tray import SystemTrayManager, create_tray_icon
from app.ui import MainWindow, ModeSelectorDialog, OptionPopup
import main as app_main


class TestUIAndTray(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_split_answer_and_explanation_plain_and_markdown(self):
        window = MainWindow(mode="full")
        headline, explanation = window._split_answer_and_explanation(
            "Correct Answer: B. Paris\n\nExplanation:\nParis is the capital of France."
        )
        self.assertEqual(headline, "B. Paris")
        self.assertEqual(explanation, "Paris is the capital of France.")

        md_headline, md_explanation = window._split_answer_and_explanation(
            "**Correct Answer:** C. Mars\n\n**Explanation:** Known as the Red Planet."
        )
        self.assertEqual(md_headline, "C. Mars")
        self.assertEqual(md_explanation, "Known as the Red Planet.")
        window.prepare_for_quit()
        window.close()

    def test_popup_sizing_and_display(self):
        popup = OptionPopup()
        popup.show_answer("Jupiter", duration_ms=2000)
        self.assertEqual(popup.answer_label.text(), "Jupiter")
        long_width = popup.width()
        popup.show_answer("A", duration_ms=2000)
        self.assertEqual(popup.answer_label.text(), "A")
        self.assertLessEqual(popup.width(), long_width)
        popup.hide_timer.stop()
        popup.fade_anim.stop()
        popup.countdown_anim.stop()
        popup.hide()

    def test_tray_icon_and_pause_preserves_tooltip(self):
        icon = create_tray_icon("Q")
        self.assertFalse(icon.isNull())
        tray = SystemTrayManager(initial_mode="full", popup_enabled=True, popup_duration_ms=4000)
        tray.pause_action.setChecked(True)
        self.assertIn("Paused", tray.toolTip())
        tray.sync_mode("option_only")
        self.assertIn("Paused", tray.toolTip())

    def test_mode_selector_and_main_import(self):
        dialog = ModeSelectorDialog()
        self.assertIsNone(dialog.selected_mode)
        dialog._select_mode("option_only")
        self.assertEqual(dialog.selected_mode, "option_only")
        self.assertTrue(callable(app_main.main))


if __name__ == "__main__":
    unittest.main()
