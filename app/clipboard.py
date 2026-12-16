import re
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication


class ClipboardWatcher(QObject):
    """Listens to the system clipboard and emits cleaned quiz questions."""

    question_detected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.clipboard = QApplication.clipboard()
        self.is_paused = False

        # Remember whatever is already in the clipboard on startup
        self._last_text = self._clean_text(self.clipboard.text())

        # Short debounce timer so browsers/PDFs finish releasing the clipboard lock
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(50)
        self._debounce_timer.timeout.connect(self._process_clipboard)

        # Connect directly to Windows' clipboard change event
        self.clipboard.dataChanged.connect(self._on_clipboard_changed)

    def set_paused(self, paused: bool):
        """Pauses or resumes clipboard monitoring from the tray menu."""
        self.is_paused = paused
        if paused:
            self._debounce_timer.stop()

    def ignore_text(self, text: str):
        """Marks text as already seen so copying an answer from the app doesn't re-trigger AI."""
        self._last_text = self._clean_text(text)

    def _clean_text(self, text: str) -> str:
        """Removes messy extra spaces and blank lines from copied web text."""
        if not text:
            return ""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)

    def _looks_like_quiz_question(self, text: str) -> bool:
        """
        Filters out random copies (single words, huge files, URLs)
        so only likely quiz questions are sent to the AI.
        """
        if len(text) < 20 or len(text) > 2500:
            return False
        if text.lower().startswith(("http://", "https://", "www.")) and "\n" not in text:
            return False

        option_pattern = re.compile(r"(?m)^\s*(\(?[A-Da-d1-4][\.\)\:]|\-)\s+")
        if len(option_pattern.findall(text)) >= 2:
            return True

        if len(text.splitlines()) >= 3:
            return True

        if "?" in text:
            return True

        return False

    def _on_clipboard_changed(self):
        """Schedules a debounced read whenever the user presses Ctrl+C."""
        if self.is_paused:
            return
        self._debounce_timer.start()

    def _process_clipboard(self):
        """Reads and evaluates the clipboard after the brief lock window passes."""
        if self.is_paused:
            return

        raw_text = self.clipboard.text()
        cleaned_text = self._clean_text(raw_text)

        if not cleaned_text or cleaned_text == self._last_text:
            return

        self._last_text = cleaned_text

        if self._looks_like_quiz_question(cleaned_text):
            self.question_detected.emit(cleaned_text)
