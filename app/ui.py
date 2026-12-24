import ctypes
import re
import sys
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QSizeGrip,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QSizePolicy, QGridLayout, QLineEdit, QListWidget, QBoxLayout, QScrollArea
from app.design import Combo, Button, Loading, palette, style, icon


def _apply_ambient_shadow(widget: QWidget, blur: int = 28, y_offset: int = 8):
    """Adds a soft floating drop shadow around a glass card."""
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, y_offset)
    shadow.setColor(QColor(0, 0, 0, 150))
    widget.setGraphicsEffect(shadow)


class DraggableHeader(QWidget):
    """Custom frameless title bar that supports smooth native Windows 11 dragging."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            win_handle = self.window().windowHandle()
            if win_handle and win_handle.startSystemMove():
                event.accept()
                return
            self._drag_pos = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


class ModeCard(QFrame):
    """Clickable glass card used on the startup mode selector."""

    clicked = Signal()

    def __init__(self, badge_text: str, accent_hex: str, title: str, description: str):
        super().__init__()
        self.setObjectName("ModeCard")
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        badge = QLabel(badge_text)
        badge.setFixedHeight(26)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(
            f"""
            background-color: {accent_hex};
            color: #ffffff;
            border-radius: 7px;
            padding: 0 10px;
            font-size: 11px;
            font-weight: 700;
            """
        )

        badge_row = QHBoxLayout()
        badge_row.addWidget(badge)
        badge_row.addStretch()

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #f8fafc; background: transparent;")

        desc_lbl = QLabel(description)
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet("font-size: 12px; color: #94a3b8; background: transparent;")

        layout.addLayout(badge_row)
        layout.addWidget(title_lbl)
        layout.addWidget(desc_lbl)
        layout.addStretch()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()


class ModeSelectorDialog(QDialog):
    """Frameless glassmorphic startup dialog with side-by-side mode cards."""

    def __init__(self):
        super().__init__()
        self.selected_mode = None

        self.setWindowTitle("AI Quiz Assistant - Select Mode")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(570, 360)
        self.setStyleSheet(style(palette()))

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)

        shell = QFrame()
        shell.setObjectName("Shell")
        _apply_ambient_shadow(shell)
        outer.addWidget(shell)

        layout = QVBoxLayout(shell)
        layout.setContentsMargins(20, 14, 20, 20)
        layout.setSpacing(14)

        # Compact draggable header
        header = DraggableHeader()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        logo_lbl = QLabel()
        logo_lbl.setPixmap(icon("Spark", "#34d399", 26).pixmap(26, 26))
        logo_lbl.setStyleSheet("background: transparent;")

        app_title = QLabel("AI Quiz Assistant")
        app_title.setObjectName("AppTitle")

        close_btn = QPushButton("×")
        close_btn.setObjectName("CloseBtn")
        close_btn.setText("")
        close_btn.setIcon(icon("Close", "#fafafa"))
        close_btn.setFixedSize(34, 34)
        close_btn.clicked.connect(self.reject)

        header_layout.addWidget(logo_lbl)
        header_layout.addWidget(app_title)
        header_layout.addStretch()
        header_layout.addWidget(close_btn)

        # Prompt heading
        heading = QLabel("Choose Your Answer Mode")
        heading.setObjectName("DialogHeading")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("Switch anytime from the window header or system tray.")
        subtitle.setObjectName("MutedText")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Side-by-side glass mode cards
        cards_row = QHBoxLayout()
        cards_row.setSpacing(12)

        full_card = ModeCard(
            badge_text="FULL VIEW",
            accent_hex="#047857",
            title="Full Answer Mode",
            description="Opens the glass window with the correct option and a concise explanation.",
        )
        full_card.clicked.connect(lambda: self._select_mode("full"))

        option_card = ModeCard(
            badge_text="SILENT",
            accent_hex="#5855b9",
            title="Option-Only Mode",
            description="Stays hidden in the tray and flashes only A, B, C, D, or E in a sleek corner badge.",
        )
        option_card.clicked.connect(lambda: self._select_mode("option_only"))

        cards_row.addWidget(full_card)
        cards_row.addWidget(option_card)

        layout.addWidget(header)
        layout.addWidget(heading)
        layout.addWidget(subtitle)
        layout.addSpacing(2)
        layout.addLayout(cards_row, 1)

    def _select_mode(self, mode: str):
        self.selected_mode = mode
        self.accept()


def label(text, role=""):
    widget = QLabel(text)
    widget.setObjectName(role)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    return widget


def card(name, horizontal=False, margin=14):
    frame = QFrame()
    frame.setObjectName(name)
    box = QHBoxLayout(frame) if horizontal else QVBoxLayout(frame)
    box.setContentsMargins(margin, margin, margin, margin)
    box.setSpacing(9)
    return frame, box


class QuestionView(QWidget):
    def __init__(self):
        super().__init__()
        self.raw = self.placeholder = ""
        self.rows = []
        self.columns = 0
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(14)
        self.stem = label("", "Heading")
        self.stem.setWordWrap(True)
        self.stem.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        box.addWidget(self.stem)
        self.grid = QGridLayout()
        self.grid.setSpacing(8)
        box.addLayout(self.grid)

    def setPlaceholderText(self, text):
        self.placeholder = text
        if not self.raw:
            self.stem.setText(text)

    def toPlainText(self):
        return self.raw

    def clear(self):
        self.present("", "")

    def present(self, text, answer):
        self.raw = text
        for row in self.rows:
            self.grid.removeWidget(row)
            row.hide()
            row.deleteLater()
        self.rows.clear()
        self.columns = 0
        matches = list(re.finditer(r"(?m)^\(?([a-eA-E])[.):]\s+", text))
        if len(matches) < 2:
            matches = list(re.finditer(r"(?<!\S)\(?([a-eA-E])[.)]\s+", text))
        keys = "".join(m[1].upper() for m in matches)
        if len(keys) < 2 or keys != "ABCDE"[:len(keys)]:
            self.stem.setText(text or self.placeholder)
            return
        self.stem.setText(text[:matches[0].start()].strip())
        for i, m in enumerate(matches):
            end = matches[i+1].start() if i+1 < len(keys) else len(text)
            value = text[m.end():end].strip()
            active = keys[i] == answer
            row, box = card("Selected" if active else "Choice", True, 9)
            badge = label(keys[i], "Picked" if active else "Badge")
            badge.setFixedSize(26, 26)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            box.addWidget(badge)
            row.body = label(value)
            row.body.setWordWrap(True)
            row.body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            box.addWidget(row.body, 1)
            if active:
                tick = label("")
                tick.setPixmap(icon("Check", self.window().colors["mark"]).pixmap(18, 18))
                box.addWidget(tick)
            self.rows.append(row)
        self.reflow()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()

    def reflow(self):
        cols = 2 if self.width() >= 520 and all(
            "\n" not in row.body.text() and row.body.fontMetrics().horizontalAdvance(row.body.text())
            < self.width()//2 - 95 for row in self.rows) else 1
        if cols == self.columns:
            return
        self.columns = cols
        for row in self.rows:
            self.grid.removeWidget(row)
        for i, row in enumerate(self.rows):
            self.grid.addWidget(row, i//cols, i%cols)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, int(cols == 2))


class HistoryDrawer(QFrame):
    chosen = Signal(str, str)
    cleared = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("Drawer")
        self.items = []
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 18, 16, 18)
        box.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(label("Session history", "Title"))
        top.addStretch()
        close = Button("Close", flat=True)
        close.clicked.connect(self.hide)
        top.addWidget(close)
        box.addLayout(top)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search questions and answers")
        self.search.setClearButtonEnabled(True)
        box.addWidget(self.search)
        self.listing = QListWidget()
        self.listing.setWordWrap(False)
        self.listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        box.addWidget(self.listing)
        self.detail = QTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setMaximumHeight(156)
        box.addWidget(self.detail)
        self.open_btn = QPushButton("Show answer")
        self.open_btn.setObjectName("Primary")
        self.open_btn.clicked.connect(self.select)
        box.addWidget(self.open_btn)
        clear = Button("Clear", "Clear history", True)
        clear.clicked.connect(self.cleared.emit)
        box.addWidget(clear)
        self.search.textChanged.connect(self.refresh)
        self.listing.currentRowChanged.connect(self.preview)
        self.listing.itemDoubleClicked.connect(self.select)
        self.slide = QPropertyAnimation(self, b"pos", self)
        self.slide.setDuration(230)
        self.slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.hide()

    def refresh(self):
        query = self.search.text().casefold()
        self.matches = [pair for pair in self.items if query in "\n".join(pair).casefold()]
        self.listing.clear()
        for q, a in self.matches:
            fm = self.listing.fontMetrics()
            title = fm.elidedText(q.splitlines()[0], Qt.TextElideMode.ElideRight, 268)
            summary = fm.elidedText(a.splitlines()[0].removeprefix("Correct Answer: "), Qt.TextElideMode.ElideRight, 268)
            self.listing.addItem(title + "\n" + summary)
        self.open_btn.setEnabled(bool(self.matches))
        self.listing.setCurrentRow(0)
        self.preview(self.listing.currentRow())

    def preview(self, i):
        self.detail.setPlainText("\n\n".join(self.matches[i]) if i >= 0 else "No matching questions")

    def select(self):
        i = self.listing.currentRow()
        if i >= 0:
            self.chosen.emit(*self.matches[i])
            self.hide()

    def place(self):
        self.slide.stop()
        self.setGeometry(self.parent().width()-360, 0, 360, self.parent().height())

    def reveal(self, items):
        self.items = items.copy()
        self.search.clear()
        self.refresh()
        self.place()
        self.show()
        self.raise_()
        self.search.setFocus()
        self.slide.setStartValue(QPoint(self.parent().width(), 0))
        self.slide.setEndValue(self.pos())
        self.slide.start()


class MainWindow(QMainWindow):
    """Frameless Hybrid Glassmorphism main window for Full Answer Mode."""

    mode_changed = Signal(str)
    popup_enabled_changed = Signal(bool)
    popup_duration_changed = Signal(int)
    minimized_to_tray = Signal()
    answer_copied = Signal(str)

    def __init__(
        self,
        mode: str = "full",
        popup_enabled: bool = True,
        popup_duration_ms: int = 4000,
    ):
        super().__init__()
        self.current_mode = mode
        self._force_quit = False
        self._raw_answer = ""

        self.setWindowTitle("AI Quiz Assistant")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(778, 704)
        self.setMinimumSize(530, 475)
        wrapper = QWidget()
        self.setCentralWidget(wrapper)
        outer = QVBoxLayout(wrapper)
        outer.setContentsMargins(10, 10, 10, 10)
        self.shell, layout = card("Shell", margin=18)
        _apply_ambient_shadow(self.shell, 19, 3)
        outer.addWidget(self.shell)
        header = DraggableHeader()
        head = QHBoxLayout(header)
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(6)
        self.logo = label("")
        head.addWidget(self.logo)
        head.addSpacing(4)
        head.addWidget(label("Quiz Assistant", "Title"))
        head.addSpacing(6)
        self.status_pill = label("")
        head.addWidget(self.status_pill)
        head.addStretch()
        self.tools = {"Settings": Button("Settings", flat=True)}
        head.addWidget(self.tools["Settings"])
        for name, action in [("Minimize", self.showMinimized), ("Maximize", self.toggle_size), ("Close", self.close)]:
            control = Button(name, flat=True)
            control.clicked.connect(action)
            head.addWidget(control)
        layout.addWidget(header)
        self.bar = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        switch, segment = card("Switch", True, 3)
        segment.setSpacing(2)
        self.full_seg_btn = QPushButton("Full Answer")
        self.option_seg_btn = QPushButton("Option Only")
        for button, value in [(self.full_seg_btn, "full"), (self.option_seg_btn, "option_only")]:
            button.setCheckable(True)
            button.setObjectName("Segment")
            button.clicked.connect(lambda checked=False, v=value: self._on_segment_clicked(v))
            segment.addWidget(button)
        self.bar.addWidget(switch)
        actions = QHBoxLayout()
        actions.addStretch()
        for name in ("Clipboard", "Screenshot", "Retry", "History"):
            button = Button(name, name)
            self.tools[name] = button
            actions.addWidget(button)
        self.bar.addLayout(actions, 1)
        layout.addLayout(self.bar)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll = scroll
        content = QWidget()
        scroll.setWidget(content)
        body = QVBoxLayout(content)
        body.setContentsMargins(0, 4, 6, 4)
        body.setSpacing(12)
        layout.addWidget(scroll, 1)
        panel, qbox = card("Panel", margin=17)
        qhead = QHBoxLayout()
        qhead.addWidget(label("QUESTION", "Section"))
        qhead.addStretch()
        self.copy_question = Button("Copy", "Copy question", True)
        self.copy_question.clicked.connect(self.copy_source)
        self.copy_question.setEnabled(False)
        qhead.addWidget(self.copy_question)
        qbox.addLayout(qhead)
        self.question_box = QuestionView()
        self.question_box.setPlaceholderText("Copy a multiple-choice question or select a screenshot.")
        qbox.addWidget(self.question_box)
        body.addWidget(panel)
        self.answer_banner, banner = card("Banner", True)
        self.answer_headline = label("", "Highlight")
        self.answer_headline.setWordWrap(True)
        self.answer_headline.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        col = QVBoxLayout()
        col.addWidget(label("ANSWER", "Section"))
        col.addWidget(self.answer_headline)
        banner.addLayout(col, 1)
        self.copy_btn = Button("Copy", "Copy Answer")
        self.copy_btn.clicked.connect(self._copy_answer)
        banner.addWidget(self.copy_btn)
        self.answer_banner.hide()
        body.addWidget(self.answer_banner)
        exp, explain = card("Panel", margin=17)
        self.exp_title = label("EXPLANATION", "Section")
        self.exp_title.setFixedHeight(18)
        explain.addWidget(self.exp_title)
        self.loading = Loading()
        explain.addWidget(self.loading)
        self.answer_box = QTextEdit()
        self.answer_box.setReadOnly(True)
        self.answer_box.setMinimumHeight(76)
        self.answer_box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        self.answer_box.setPlaceholderText("Your explanation will appear here.")
        explain.addWidget(self.answer_box, 1)
        body.addWidget(exp, 1)
        footer = QHBoxLayout()
        self.popup_checkbox = QCheckBox("Option pop-up")
        self.popup_checkbox.toggled.connect(self._on_popup_checkbox_toggled)
        footer.addWidget(self.popup_checkbox)
        self.duration_combo = Combo()
        for seconds in range(2, 11, 2):
            self.duration_combo.addItem(f"{seconds}s", seconds * 1000)
        self.duration_combo.currentIndexChanged.connect(self._on_duration_combo_changed)
        footer.addWidget(self.duration_combo)
        footer.addStretch()
        self.clear_btn = Button("Clear", "Clear", True)
        self.clear_btn.clicked.connect(self.clear_display)
        footer.addWidget(self.clear_btn)
        layout.addLayout(footer)
        metrics = QHBoxLayout()
        self.stats = label("", "Muted")
        self.stats.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        metrics.addWidget(self.stats)
        metrics.addStretch()
        metrics.addWidget(QSizeGrip(self))
        layout.addLayout(metrics)
        self.drawer = HistoryDrawer(self.shell)
        self.drawer.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.count = self.hits = self.total = 0
        self.update_stats()
        self.apply_theme()
        self.set_mode(mode)
        self.set_status("listening")
        self.set_popup_enabled(popup_enabled)
        self.set_popup_duration(popup_duration_ms)

    def toggle_size(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "drawer"):
            self.bar.setDirection(QBoxLayout.Direction.TopToBottom if self.width() < 725
                                  else QBoxLayout.Direction.LeftToRight)
            if self.drawer.isVisible():
                QTimer.singleShot(0, self.drawer.place)

    def apply_theme(self, light=False, accent="#10b981", size=14):
        self.colors = palette(light, accent)
        css = style(self.colors, size)
        if sys.platform == "win32" and QApplication.platformName() == "windows" and sys.getwindowsversion().build >= 22621:
            # DWMWA_SYSTEMBACKDROP_TYPE / DWMSBT_TRANSIENTWINDOW. Keep the opaque fallback.
            backdrop = ctypes.c_int(3)
            result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(int(self.winId())), 38, ctypes.byref(backdrop), ctypes.sizeof(backdrop))
            if result == 0:
                tint = "rgba(244,246,248,229)" if light else "rgba(9,9,11,230)"
                css = css.replace("stop:1 " + self.colors["bg"], "stop:1 " + tint)
        self.setStyleSheet(css)
        self.logo.setPixmap(icon("Spark", self.colors["mark"], 28).pixmap(28, 28))
        self.loading.colors = self.colors
        for button in self.findChildren(Button):
            button.recolor(self.colors)
        self.question_box.columns = 0
        self.question_box.reflow()

    def update_stats(self, elapsed=None, cached=False):
        if elapsed is not None:
            self.count += 1
            self.total += elapsed
            self.hits += int(cached)
        avg = self.total / max(self.count, 1)
        self.stats.setText(f"Gemini    \u00b7    {self.count} answered    \u00b7    {avg:.2f}s average    \u00b7    {self.hits} cached")

    def copy_source(self):
        text = self.question_box.toPlainText()
        if text:
            self.answer_copied.emit(text)
            QApplication.clipboard().setText(text)
            self.copy_question.setText("Copied")
            QTimer.singleShot(1400, lambda: self.copy_question.setText("Copy question"))

    def _on_segment_clicked(self, mode: str):
        if mode == self.current_mode:
            self.set_mode(mode)
            return
        self.set_mode(mode)
        self.mode_changed.emit(mode)

    def set_mode(self, mode: str):
        """Updates the active mode and segmented pill state."""
        self.current_mode = mode
        self.full_seg_btn.setChecked(mode == "full")
        self.option_seg_btn.setChecked(mode == "option_only")

    def toggle_mode(self):
        """Switches between Full Answer and Option-Only mode."""
        new_mode = "option_only" if self.current_mode == "full" else "full"
        self.set_mode(new_mode)
        self.mode_changed.emit(new_mode)

    def _on_popup_checkbox_toggled(self, enabled: bool):
        self.duration_combo.setEnabled(enabled)
        self.popup_enabled_changed.emit(enabled)

    def _on_duration_combo_changed(self, index: int):
        duration_ms = self.duration_combo.itemData(index)
        if duration_ms is not None:
            self.popup_duration_changed.emit(int(duration_ms))

    def set_popup_enabled(self, enabled: bool):
        """Syncs the pop-up checkbox state from the tray menu or saved settings."""
        self.popup_checkbox.blockSignals(True)
        self.popup_checkbox.setChecked(enabled)
        self.popup_checkbox.blockSignals(False)
        self.duration_combo.setEnabled(enabled)

    def set_popup_duration(self, duration_ms: int):
        """Syncs the duration dropdown from the tray menu or saved settings."""
        idx = self.duration_combo.findData(duration_ms)
        if idx >= 0:
            self.duration_combo.blockSignals(True)
            self.duration_combo.setCurrentIndex(idx)
            self.duration_combo.blockSignals(False)

    def bring_to_front(self):
        """Reliably brings the window to the foreground above other apps on Windows."""
        if not self.isMaximized():
            self.showNormal()
        else:
            self.show()
        if sys.platform == "win32" and QApplication.platformName() == "windows":
            hwnd = int(self.winId())
            user32 = ctypes.windll.user32
            HWND_TOPMOST = -1
            HWND_NOTOPMOST = -2
            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            SWP_SHOWWINDOW = 0x0040
            flags = SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW
            user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, flags)
            user32.SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, flags)
        self.raise_()
        self.activateWindow()

    def set_status(self, status: str):
        """Updates the live status dot in the header (listening, thinking, paused, error)."""
        styles = {
            "listening": ("● Listening", "#34d399"),
            "thinking": ("● Thinking...", "#fbbf24"),
            "manual": ("Manual", "#94a3b8"),
            "paused": ("● Paused", "#94a3b8"),
            "error": ("● Error", "#fb7185"),
        }
        text, color = styles.get(status, ("● Listening", "#34d399"))
        if self.colors["bg"] == "#f4f6f8":
            color = {"listening": "#047857", "error": "#be123c", "thinking": "#92400e"}.get(status, "#475569")
        self.status_pill.setText(text)
        self.status_pill.setStyleSheet(
            f"""
            background-color: rgba(255, 255, 255, 14);
            border: 1px solid rgba(255, 255, 255, 24);
            border-radius: 10px;
            padding: 3px 10px;
            font-size: 11px;
            font-weight: 600;
            color: {color};
            """
        )

    def _split_answer_and_explanation(self, text: str) -> tuple[str, str]:
        """Splits Gemini's structured reply into (headline_answer, explanation_body)."""
        match = re.search(
            r"(?:\*\*\s*)?Correct Answer:\s*(?:\*\*\s*)?(.+?)(?:\n\s*(?:\*\*\s*)?Explanation:\s*(?:\*\*\s*)?(.*))?$",
            text.strip(),
            re.IGNORECASE | re.DOTALL,
        )
        if match:
            headline = match.group(1).strip().strip("*").strip()
            explanation = (match.group(2) or "").strip()
            return headline, explanation
        return "", text.strip()

    def display_result(self, question: str, answer: str):
        """Displays the question and splits structured AI answers into banner + explanation."""
        self.scroll.verticalScrollBar().setValue(0)
        letter = answer.removeprefix("Correct Answer: ")[:1]
        self.question_box.present(question, letter)
        self.copy_question.setEnabled(bool(question))
        self.exp_title.setText("EXPLANATION")
        self.loading.stop()
        self.answer_box.show()
        self._raw_answer = answer

        if answer.strip() == "Thinking...":
            self.answer_banner.hide()
            self.loading.begin()
            self.answer_box.hide()
            return

        headline, explanation = self._split_answer_and_explanation(answer)
        if headline:
            self.answer_headline.setText(headline)
            self.answer_banner.show()
            self.answer_box.setPlainText(explanation or "No additional explanation provided.")
        else:
            self.answer_banner.hide()
            self.exp_title.setText("ANSWER")
            self.answer_box.setPlainText(answer)

    def display_error(self, error_text: str):
        """Shows a clean error message in the explanation box."""
        self.answer_banner.hide()
        self.loading.stop()
        self.exp_title.setText("REQUEST FAILED")
        self.answer_box.show()
        self.answer_box.setPlainText(error_text)

    def _copy_answer(self):
        """Copies the highlighted answer to clipboard without re-triggering the watcher."""
        text_to_copy = self.answer_headline.text().strip() or self._raw_answer.strip()
        if not text_to_copy:
            return
        self.answer_copied.emit(text_to_copy)
        QApplication.clipboard().setText(text_to_copy)
        self.copy_btn.setText("Copied!")
        QTimer.singleShot(1500, lambda: self.copy_btn.setText("Copy Answer"))

    def clear_display(self):
        """Clears the question, answer banner, and explanation boxes."""
        self._raw_answer = ""
        self.loading.stop()
        self.answer_box.show()
        self.exp_title.setText("EXPLANATION")
        self.copy_question.setEnabled(False)
        self.question_box.clear()
        self.answer_headline.clear()
        self.answer_banner.hide()
        self.answer_box.clear()

    def prepare_for_quit(self):
        """Allows the window to close permanently when quitting from the tray."""
        self._force_quit = True

    def closeEvent(self, event):
        """Hides to system tray when the user clicks X instead of quitting."""
        if self._force_quit:
            event.accept()
        else:
            event.ignore()
            self.hide()
            self.minimized_to_tray.emit()


class OptionPopup(QWidget):
    """Animated frosted-glass corner badge with a micro countdown bar."""

    def __init__(self):
        super().__init__()
        self.corner = "Bottom right"
        self.accent = "#34d399"
        self._is_fading_out = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(10, 10, 10, 10)
        outer_layout.setSizeConstraint(QVBoxLayout.SizeConstraint.SetFixedSize)

        self.card = QFrame()
        self.card.setObjectName("PopupCard")
        _apply_ambient_shadow(self.card, blur=20, y_offset=6)
        outer_layout.addWidget(self.card)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(20, 12, 20, 10)
        card_layout.setSpacing(4)

        self.caption_label = QLabel("ANSWER")
        self.caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.answer_label = QLabel("")
        self.answer_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.answer_label.setWordWrap(True)
        self.answer_label.setMaximumWidth(280)

        self.countdown_bar = QProgressBar()
        self.countdown_bar.setRange(0, 1000)
        self.countdown_bar.setValue(1000)
        self.countdown_bar.setTextVisible(False)
        self.countdown_bar.setFixedHeight(3)

        card_layout.addWidget(self.caption_label)
        card_layout.addWidget(self.answer_label)
        card_layout.addSpacing(4)
        card_layout.addWidget(self.countdown_bar)

        # Auto-hide timer
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self._fade_out)

        # Smooth opacity fade animation
        self.fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self.fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade_anim.finished.connect(self._on_fade_finished)

        # Micro countdown bar animation
        self.countdown_anim = QPropertyAnimation(self.countdown_bar, b"value", self)

    def _apply_style(self, accent_color: str, border_rgba: str, font_size: int = 28):
        self.card.setStyleSheet(
            f"""
            QFrame#PopupCard {{
                background-color: rgba(0, 0, 0, 238);
                border: 1.5px solid {border_rgba};
                border-radius: 14px;
            }}
            """
        )
        self.caption_label.setStyleSheet(
            """
            color: #94a3b8;
            font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 1.2px;
            background: transparent;
            """
        )
        self.answer_label.setStyleSheet(
            f"""
            color: {accent_color};
            font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
            font-size: {font_size}px;
            font-weight: 700;
            background: transparent;
            """
        )
        self.countdown_bar.setStyleSheet(
            f"""
            QProgressBar {{
                background-color: rgba(255, 255, 255, 22);
                border: none;
                border-radius: 1px;
            }}
            QProgressBar::chunk {{
                background-color: {accent_color};
                border-radius: 1px;
            }}
            """
        )

    def _position_bottom_right(self):
        self.card.adjustSize()
        self.adjustSize()
        primary = QApplication.primaryScreen()
        if not primary:
            return
        screen = primary.availableGeometry()
        margin = 14
        x = screen.right() - self.width() - margin
        y = screen.bottom() - self.height() - margin
        if "left" in self.corner:
            x = screen.left() + margin
        if "Top" in self.corner:
            y = screen.top() + margin
        self.move(x, y)

    def _present(self, duration_ms: int):
        self.hide_timer.stop()
        self.fade_anim.stop()
        self.countdown_anim.stop()
        self._is_fading_out = False

        self._position_bottom_right()
        self.setWindowOpacity(0.0)
        self.show()

        # Fade in smoothly
        self.fade_anim.setDuration(180)
        self.fade_anim.setStartValue(0.0)
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.start()

        # Shrink countdown bar over the display duration
        self.countdown_bar.setValue(1000)
        self.countdown_anim.setDuration(duration_ms)
        self.countdown_anim.setStartValue(1000)
        self.countdown_anim.setEndValue(0)
        self.countdown_anim.start()

        self.hide_timer.start(duration_ms)

    def _fade_out(self):
        self._is_fading_out = True
        self.fade_anim.stop()
        self.fade_anim.setDuration(220)
        self.fade_anim.setStartValue(self.windowOpacity())
        self.fade_anim.setEndValue(0.0)
        self.fade_anim.start()

    def _on_fade_finished(self):
        if self._is_fading_out:
            self._is_fading_out = False
            self.hide()

    def show_answer(self, text: str, duration_ms: int = 4000):
        """Displays the correct option (or short answer) with smooth fade and countdown."""
        self.caption_label.setText("ANSWER")
        self.answer_label.setText(text)
        font_size = 28 if len(text) <= 2 else 16
        self._apply_style(self.accent, self.accent, font_size=font_size)
        self._present(duration_ms)

    def show_error(self, message: str = "API Error", duration_ms: int = 4000):
        """Displays a brief rose-tinted badge if something fails in Option-Only Mode."""
        self.caption_label.setText("ERROR")
        self.answer_label.setText(message)
        self._apply_style("#fb7185", "rgba(251, 113, 133, 165)", font_size=16)
        self._present(duration_ms)

    def mousePressEvent(self, event):
        """Clicking the pop-up dismisses it immediately."""
        self.hide_timer.stop()
        self.countdown_anim.stop()
        self._fade_out()
