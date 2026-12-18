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
from app.tray import render_brand_pixmap

GLASS_STYLESHEET = """
QWidget {
    color: #e2e8f0;
    font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
    font-size: 13px;
}

/* Main frosted glass shell */
QFrame#GlassWindow {
    background-color: rgba(0, 0, 0, 242);
    border: 1px solid rgba(255, 255, 255, 34);
    border-radius: 16px;
}

/* Subtle frosted inner cards */
QFrame#GlassCard {
    background-color: rgba(255, 255, 255, 11);
    border: 1px solid rgba(255, 255, 255, 24);
    border-radius: 12px;
}

/* Emerald highlighted answer banner */
QFrame#AnswerBanner {
    background-color: rgba(16, 185, 129, 28);
    border: 1px solid rgba(52, 211, 153, 95);
    border-radius: 12px;
}

/* Clickable startup mode cards */
QFrame#ModeCard {
    background-color: rgba(255, 255, 255, 12);
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: 14px;
}
QFrame#ModeCard:hover {
    background-color: rgba(56, 189, 248, 26);
    border: 1px solid rgba(56, 189, 248, 165);
}

QLabel#AppTitle {
    font-size: 15px;
    font-weight: 700;
    color: #f8fafc;
    background: transparent;
}
QLabel#DialogHeading {
    font-size: 19px;
    font-weight: 700;
    color: #ffffff;
    background: transparent;
}
QLabel#MutedText {
    color: #94a3b8;
    font-size: 12px;
    background: transparent;
}
QLabel#SectionLabel {
    color: #94a3b8;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.8px;
    background: transparent;
}
QLabel#AnswerHeadline {
    color: #ecfdf5;
    font-size: 15px;
    font-weight: 700;
    background: transparent;
}
QLabel#StatusPill {
    background-color: rgba(255, 255, 255, 14);
    border: 1px solid rgba(255, 255, 255, 24);
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 600;
}

/* Window minimize & close icon buttons */
QPushButton#WindowControlBtn {
    background: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 7px;
    font-size: 15px;
    font-weight: 600;
}
QPushButton#WindowControlBtn:hover {
    background-color: rgba(255, 255, 255, 22);
    color: #ffffff;
}
QPushButton#CloseBtn {
    background: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 7px;
    font-size: 16px;
    font-weight: 600;
}
QPushButton#CloseBtn:hover {
    background-color: rgba(244, 63, 94, 185);
    color: #ffffff;
}

/* Segmented mode switcher pill */
QFrame#SegmentedBar {
    background-color: rgba(255, 255, 255, 10);
    border: 1px solid rgba(255, 255, 255, 24);
    border-radius: 10px;
}
QPushButton#SegmentBtn {
    background: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 7px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#SegmentBtn:hover {
    color: #f8fafc;
}
QPushButton#SegmentBtn:checked {
    background-color: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #4f46e5,
        stop: 1 #06b6d4
    );
    color: #ffffff;
}

/* Action buttons */
QPushButton#GlassButton {
    background-color: rgba(255, 255, 255, 16);
    color: #e2e8f0;
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#GlassButton:hover {
    background-color: rgba(255, 255, 255, 30);
    color: #ffffff;
}
QPushButton#CopyBtn {
    background-color: rgba(16, 185, 129, 45);
    color: #a7f3d0;
    border: 1px solid rgba(52, 211, 153, 110);
    border-radius: 7px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 700;
}
QPushButton#CopyBtn:hover {
    background-color: rgba(16, 185, 129, 85);
    color: #ffffff;
}

/* Translucent text areas */
QTextEdit {
    background: transparent;
    color: #e2e8f0;
    border: none;
    selection-background-color: rgba(6, 182, 212, 110);
}
QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 2px 0;
}
QScrollBar::handle:vertical {
    background: rgba(255, 255, 255, 45);
    border-radius: 3px;
    min-height: 24px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

/* Option-Only settings bar controls */
QCheckBox#GlassCheck {
    color: #cbd5e1;
    font-size: 12px;
    font-weight: 600;
    spacing: 7px;
    background: transparent;
}
QCheckBox#GlassCheck::indicator {
    width: 15px;
    height: 15px;
    border-radius: 4px;
    border: 1px solid rgba(255, 255, 255, 55);
    background-color: rgba(255, 255, 255, 14);
}
QCheckBox#GlassCheck::indicator:checked {
    background-color: #06b6d4;
    border: 1px solid #22d3ee;
}
QComboBox#GlassCombo {
    background-color: rgba(255, 255, 255, 16);
    color: #f8fafc;
    border: 1px solid rgba(255, 255, 255, 32);
    border-radius: 7px;
    padding: 3px 10px;
    font-size: 12px;
    font-weight: 600;
    min-width: 58px;
}
QComboBox#GlassCombo:disabled {
    color: #64748b;
    background-color: rgba(255, 255, 255, 8);
    border: 1px solid rgba(255, 255, 255, 16);
}
QComboBox#GlassCombo::drop-down {
    border: none;
    width: 18px;
}
QComboBox#GlassCombo QAbstractItemView {
    background-color: #28282c;
    color: #f8fafc;
    border: 1px solid rgba(255, 255, 255, 40);
    selection-background-color: #0891b2;
    outline: 0;
}
"""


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
        self.setFixedSize(500, 310)
        self.setStyleSheet(GLASS_STYLESHEET)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)

        shell = QFrame()
        shell.setObjectName("GlassWindow")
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
        logo_lbl.setPixmap(render_brand_pixmap(26, label="Q"))
        logo_lbl.setStyleSheet("background: transparent;")

        app_title = QLabel("AI Quiz Assistant")
        app_title.setObjectName("AppTitle")

        close_btn = QPushButton("×")
        close_btn.setObjectName("CloseBtn")
        close_btn.setFixedSize(28, 28)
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
            accent_hex="#4f46e5",
            title="Full Answer Mode",
            description="Opens the glass window with the correct option and a concise explanation.",
        )
        full_card.clicked.connect(lambda: self._select_mode("full"))

        option_card = ModeCard(
            badge_text="SILENT",
            accent_hex="#0891b2",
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
        self.resize(620, 540)
        self.setMinimumSize(500, 440)
        self.setStyleSheet(GLASS_STYLESHEET)

        # Transparent outer wrapper gives room for the ambient shadow
        wrapper = QWidget()
        self.setCentralWidget(wrapper)
        outer = QVBoxLayout(wrapper)
        outer.setContentsMargins(14, 14, 14, 14)

        self.shell = QFrame()
        self.shell.setObjectName("GlassWindow")
        _apply_ambient_shadow(self.shell)
        outer.addWidget(self.shell)

        layout = QVBoxLayout(self.shell)
        layout.setContentsMargins(20, 14, 20, 16)
        layout.setSpacing(12)

        # 1. Draggable custom header bar
        header = DraggableHeader()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)

        logo_lbl = QLabel()
        logo_lbl.setPixmap(render_brand_pixmap(28, label="Q"))
        logo_lbl.setStyleSheet("background: transparent;")

        title = QLabel("AI Quiz Assistant")
        title.setObjectName("AppTitle")

        self.status_pill = QLabel("● Listening")
        self.status_pill.setObjectName("StatusPill")

        # Segmented mode switcher pill
        seg_bar = QFrame()
        seg_bar.setObjectName("SegmentedBar")
        seg_layout = QHBoxLayout(seg_bar)
        seg_layout.setContentsMargins(3, 3, 3, 3)
        seg_layout.setSpacing(2)

        self.full_seg_btn = QPushButton("Full Answer")
        self.full_seg_btn.setObjectName("SegmentBtn")
        self.full_seg_btn.setCheckable(True)
        self.full_seg_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.full_seg_btn.clicked.connect(lambda: self._on_segment_clicked("full"))

        self.option_seg_btn = QPushButton("Option Only")
        self.option_seg_btn.setObjectName("SegmentBtn")
        self.option_seg_btn.setCheckable(True)
        self.option_seg_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.option_seg_btn.clicked.connect(lambda: self._on_segment_clicked("option_only"))

        seg_layout.addWidget(self.full_seg_btn)
        seg_layout.addWidget(self.option_seg_btn)

        min_btn = QPushButton("—")
        min_btn.setObjectName("WindowControlBtn")
        min_btn.setFixedSize(28, 28)
        min_btn.setToolTip("Minimize")
        min_btn.clicked.connect(self.showMinimized)

        close_btn = QPushButton("×")
        close_btn.setObjectName("CloseBtn")
        close_btn.setFixedSize(28, 28)
        close_btn.setToolTip("Hide to System Tray")
        close_btn.clicked.connect(self.close)

        header_layout.addWidget(logo_lbl)
        header_layout.addWidget(title)
        header_layout.addWidget(self.status_pill)
        header_layout.addStretch()
        header_layout.addWidget(seg_bar)
        header_layout.addWidget(min_btn)
        header_layout.addWidget(close_btn)

        # Subtle horizontal divider
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background-color: rgba(255, 255, 255, 20); border: none;")

        # 2. Detected Question glass card
        q_label = QLabel("DETECTED QUESTION")
        q_label.setObjectName("SectionLabel")

        q_card = QFrame()
        q_card.setObjectName("GlassCard")
        q_card_layout = QVBoxLayout(q_card)
        q_card_layout.setContentsMargins(12, 10, 12, 10)

        self.question_box = QTextEdit()
        self.question_box.setReadOnly(True)
        self.question_box.setPlaceholderText("Copy any quiz question (Ctrl+C) to analyze it here...")
        self.question_box.setMaximumHeight(110)
        q_card_layout.addWidget(self.question_box)

        # 3. Highlighted Correct Answer banner (hidden until an answer arrives)
        self.answer_banner = QFrame()
        self.answer_banner.setObjectName("AnswerBanner")
        banner_layout = QHBoxLayout(self.answer_banner)
        banner_layout.setContentsMargins(14, 10, 12, 10)
        banner_layout.setSpacing(10)

        banner_text_col = QVBoxLayout()
        banner_text_col.setSpacing(2)

        banner_tag = QLabel("CORRECT ANSWER")
        banner_tag.setStyleSheet(
            "color: #6ee7b7; font-size: 10px; font-weight: 700; letter-spacing: 0.9px; background: transparent;"
        )

        self.answer_headline = QLabel("")
        self.answer_headline.setObjectName("AnswerHeadline")
        self.answer_headline.setWordWrap(True)
        self.answer_headline.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        banner_text_col.addWidget(banner_tag)
        banner_text_col.addWidget(self.answer_headline)

        self.copy_btn = QPushButton("Copy Answer")
        self.copy_btn.setObjectName("CopyBtn")
        self.copy_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.copy_btn.clicked.connect(self._copy_answer)

        banner_layout.addLayout(banner_text_col, 1)
        banner_layout.addWidget(self.copy_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        self.answer_banner.hide()

        # 4. Explanation glass card
        exp_label = QLabel("EXPLANATION")
        exp_label.setObjectName("SectionLabel")

        exp_card = QFrame()
        exp_card.setObjectName("GlassCard")
        exp_card_layout = QVBoxLayout(exp_card)
        exp_card_layout.setContentsMargins(12, 10, 12, 10)

        self.answer_box = QTextEdit()
        self.answer_box.setReadOnly(True)
        self.answer_box.setPlaceholderText("The explanation will appear here...")
        exp_card_layout.addWidget(self.answer_box)

        # 5. Footer with Option-Only pop-up settings, Clear button, and resize grip
        footer_layout = QHBoxLayout()
        footer_layout.setContentsMargins(0, 4, 0, 0)
        footer_layout.setSpacing(10)

        self.popup_checkbox = QCheckBox("Option Pop-up")
        self.popup_checkbox.setObjectName("GlassCheck")
        self.popup_checkbox.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.popup_checkbox.toggled.connect(self._on_popup_checkbox_toggled)

        dur_label = QLabel("Duration:")
        dur_label.setObjectName("MutedText")

        self.duration_combo = QComboBox()
        self.duration_combo.setObjectName("GlassCombo")
        self.duration_combo.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        for label, ms in (("2s", 2000), ("4s", 4000), ("6s", 6000), ("8s", 8000), ("10s", 10000)):
            self.duration_combo.addItem(label, ms)
        self.duration_combo.currentIndexChanged.connect(self._on_duration_combo_changed)

        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setObjectName("GlassButton")
        self.clear_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.clear_btn.clicked.connect(self.clear_display)

        grip = QSizeGrip(self)
        grip.setFixedSize(14, 14)

        footer_layout.addWidget(self.popup_checkbox)
        footer_layout.addWidget(dur_label)
        footer_layout.addWidget(self.duration_combo)
        footer_layout.addStretch()
        footer_layout.addWidget(self.clear_btn)
        footer_layout.addWidget(grip, 0, Qt.AlignmentFlag.AlignBottom)

        # Assemble main vertical stack
        layout.addWidget(header)
        layout.addWidget(divider)
        layout.addWidget(q_label)
        layout.addWidget(q_card)
        layout.addWidget(self.answer_banner)
        layout.addWidget(exp_label)
        layout.addWidget(exp_card, 1)
        layout.addLayout(footer_layout)

        self.set_mode(mode)
        self.set_status("listening")
        self.set_popup_enabled(popup_enabled)
        self.set_popup_duration(popup_duration_ms)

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
        self.showNormal()
        if sys.platform == "win32":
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
            "paused": ("● Paused", "#94a3b8"),
            "error": ("● Error", "#fb7185"),
        }
        text, color = styles.get(status, ("● Listening", "#34d399"))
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
        self.question_box.setPlainText(question)
        self._raw_answer = answer

        if answer.strip() == "Thinking...":
            self.answer_banner.hide()
            self.answer_box.setPlainText("Analyzing question with Gemini...")
            return

        headline, explanation = self._split_answer_and_explanation(answer)
        if headline:
            self.answer_headline.setText(headline)
            self.answer_banner.show()
            self.answer_box.setPlainText(explanation or "No additional explanation provided.")
        else:
            self.answer_banner.hide()
            self.answer_box.setPlainText(answer)

    def display_error(self, error_text: str):
        """Shows a clean error message in the explanation box."""
        self.answer_banner.hide()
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
        self._apply_style("#34d399", "rgba(52, 211, 153, 165)", font_size=font_size)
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
