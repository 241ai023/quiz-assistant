"""Explicit live packaging check. Only run on Qt's isolated offscreen platform."""
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QStackedWidget


class LiveCheck:
    def __init__(self, app, window, tray, manager, watcher, logger):
        self.app = app
        self.window = window
        self.tray = tray
        self.manager = manager
        self.watcher = watcher
        self.logger = logger
        self.passed = False
        self.phase = 0
        self.pages = 0
        self.deadline = QTimer()
        self.deadline.setSingleShot(True)
        self.deadline.timeout.connect(lambda: self.finish("timeout"))

    def start(self):
        QTimer.singleShot(0, self.inspect_settings)
        self.window.tools["Settings"].click()
        if self.pages != 6:
            QTimer.singleShot(0, lambda: self.finish("settings pages"))
            return
        self.watcher.set_paused(False)
        self.manager.answered.connect(self.check_answer)
        self.manager.failed.connect(lambda short, detail: self.finish(short))
        self.deadline.start(90000)
        QTimer.singleShot(0, lambda: self.app.clipboard().setText(
            "What is 15% of 240?\n1. 24\n2. 30\n3. 36\n4. 42"
        ))

    def inspect_settings(self):
        dialog = self.app.activeModalWidget()
        if dialog:
            stack = dialog.findChild(QStackedWidget)
            if stack:
                self.pages = stack.count()
            dialog.reject()

    def check_answer(self, question, answer, mode):
        if mode == "full":
            if not (self.window.answer_headline.text().startswith("C.")
                    and "36" in self.window.answer_headline.text()
                    and self.window.answer_box.toPlainText().strip()
                    and self.window.tools["History"].isEnabled() == self.manager.client.cache_enabled
                    and len(self.window.question_box.rows) == 4
                    and self.window.question_box.rows[2].objectName() == "Selected"
                    and not self.window.loading.timer.isActive()
                    and "C. 36" in self.window.question_box.toPlainText()):
                return self.finish("full answer or history")
            if self.manager.client.cache_enabled and self.phase == 0:
                self.window.tools["History"].click()
                drawer = self.window.drawer
                drawer.search.setText("not present in the question")
                if drawer.listing.count():
                    return self.finish("history filter")
                drawer.search.setText("240")
                if drawer.listing.count() != 1:
                    return self.finish("history search")
                drawer.open_btn.click()
                self.phase = 1
                self.watcher.set_paused(False)
                self.app.clipboard().setText(question)
                return
            if self.phase and self.window.hits != 1:
                return self.finish("cache counter")
            self.logger.info("Live check passed settings, cards, full answer and session controls")
            self.window.option_seg_btn.click()
            self.watcher.set_paused(False)
            self.app.clipboard().setText("What is the average of 10, 20 and 30?\nA. 15\nB. 20\nC. 25\nD. 30")
        elif answer == "B" and self.window.answer_box.toPlainText() == "B" and self.tray.option_mode_action.isChecked():
            self.passed = True
            self.finish("passed both modes")
        else:
            self.finish("option answer or tray mode")

    def finish(self, status):
        self.deadline.stop()
        self.logger.info("Live check result: %s", status)
        self.tray.quit_action.trigger()
