from PySide6.QtCore import QBuffer, QIODevice, QRect, Qt
from PySide6.QtGui import QCursor, QColor
from PySide6.QtWidgets import QPushButton, QHBoxLayout, QWidget, QStackedWidget, QComboBox, QColorDialog
from app.design import style, palette, Combo
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel,
    QLineEdit, QListWidget, QRubberBand, QTextEdit, QVBoxLayout,
)


class Panel(QDialog):
    def __init__(self, title, action):
        super().__init__()
        self.setWindowTitle(title)
        self.setStyleSheet(style(getattr(QApplication.instance(), "quiz_palette", palette())))
        self.setMinimumWidth(440)
        self.body = QVBoxLayout(self)
        buttons = QDialogButtonBox.StandardButton
        self.buttons = QDialogButtonBox(buttons.Ok | buttons.Cancel)
        self.ok = self.buttons.button(buttons.Ok)
        self.ok.setText(action)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

    def run(self):
        self.body.addWidget(self.buttons)
        return self.exec()


def preferences(settings, client):
    dialog = Panel("Settings", "Save changes")
    dialog.resize(665, 415)
    navigation = QListWidget()
    navigation.setFixedWidth(172)
    pages = QStackedWidget()
    row = QHBoxLayout()
    row.addWidget(navigation)
    row.addWidget(pages, 1)
    dialog.body.addLayout(row)
    fields = {}

    def page(name):
        navigation.addItem(name)
        widget = QWidget()
        pages.addWidget(widget)
        layout = QFormLayout(widget)
        layout.setVerticalSpacing(16)
        heading = QLabel(name)
        heading.setObjectName("Title")
        layout.addRow(heading)
        return layout

    def choice(key, title, options, default):
        box = Combo()
        for text, value in options:
            box.addItem(text, value)
        box.setCurrentIndex(max(0, box.findData(settings.value(key, default, type=type(default)))))
        fields[key] = box.currentData
        form.addRow(title, box)
        return box

    def toggle(key, text):
        box = QCheckBox(text)
        box.setChecked(settings.value(key, True, type=bool))
        fields[key] = box.isChecked
        form.addRow(box)
        return box

    form = page("General")
    choice("startup", "On launch", [("Ask each time", "ask"), ("Full Answer", "full"),
                                     ("Option Only", "option_only")], "ask")
    toggle("automatic", "Automatically send detected questions to Gemini")
    note = QLabel("Turn this off to review questions with Clipboard before sending.")
    note.setWordWrap(True)
    form.addRow(note)
    form = page("AI configuration")
    model = QLineEdit(settings.value("model", client.model))
    fallback = QLineEdit(settings.value("fallback", client.fallback_model))
    form.addRow("Primary model", model)
    form.addRow("Fallback model", fallback)
    form.addRow(QLabel("Leave fallback empty to disable it."))
    model.textChanged.connect(lambda text: dialog.ok.setEnabled(bool(text.strip())))
    fields["model"] = lambda: model.text().strip()
    fields["fallback"] = lambda: fallback.text().strip()
    form = page("Appearance")
    choice("theme", "Theme", [("Midnight Emerald", "dark"), ("Daylight", "light")], "dark")
    choice("font_size", "Text size", [(f"{i} px", i) for i in range(12, 19)], 14)
    accent = QPushButton()
    def set_color(value):
        accent.setText(value)
        accent.setStyleSheet(f"border-left: 12px solid {value};")
    def pick():
        color = QColorDialog.getColor(QColor(accent.text()), dialog, "Accent color")
        if color.isValid():
            set_color(color.name())
    set_color(settings.value("accent", "#10b981"))
    accent.clicked.connect(pick)
    fields["accent"] = accent.text
    form.addRow("Accent color", accent)
    reset = QPushButton("Use emerald")
    reset.clicked.connect(lambda: set_color("#10b981"))
    form.addRow("", reset)
    form = page("Notifications")
    enabled = toggle("popup_enabled", "Show Option Only pop-ups")
    duration = choice("popup_duration_ms", "Duration", [(f"{s} seconds", s*1000) for s in range(2, 11, 2)], 4000)
    corners = ["Bottom right", "Bottom left", "Top right", "Top left"]
    corner = choice("corner", "Position", [(v, v) for v in corners], corners[0])
    for widget in (duration, corner):
        widget.setEnabled(enabled.isChecked())
        enabled.toggled.connect(widget.setEnabled)
    form = page("Privacy")
    choice("retention", "Session history", [("Off", 0), ("Last 10", 10), ("Last 25", 25),
                                             ("Last 50", 50)], 50)
    note = QLabel("History stays in memory until you quit. Turning it off also clears the response cache. "
                  "Automatic clipboard submission is controlled in General.")
    note.setWordWrap(True)
    form.addRow(note)
    form = page("About")
    form.addRow(QLabel("Quiz Assistant 2.0"))
    form.addRow(QLabel("Midnight Emerald   /   PySide6 and Gemini"))
    navigation.currentRowChanged.connect(pages.setCurrentIndex)
    navigation.setCurrentRow(0)
    if dialog.run():
        for key, getter in fields.items():
            settings.setValue(key, getter())
        return True
    return False


class Region(QDialog):
    def __init__(self, screen, picture):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setGeometry(screen.geometry())
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.photo = QLabel(self)
        self.photo.setGeometry(self.rect())
        self.photo.setScaledContents(True)
        self.photo.setPixmap(picture)
        self.photo.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.band = QRubberBand(QRubberBand.Shape.Rectangle, self)
        self.start = None

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            self.reject()
            return
        self.start = event.position().toPoint()
        self.band.setGeometry(QRect(self.start, self.start))
        self.band.show()

    def mouseMoveEvent(self, event):
        if self.start is not None:
            rect = QRect(self.start, event.position().toPoint()).normalized()
            self.band.setGeometry(rect.intersected(self.rect()))

    def mouseReleaseEvent(self, event):
        if self.start is not None:
            self.mouseMoveEvent(event)
            if min(self.band.width(), self.band.height()) >= 10:
                self.accept()
            else:
                self.reject()


def capture():
    screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
    photo = screen.grabWindow(0)
    if photo.isNull():
        raise ValueError("Screen capture is unavailable.")
    selector = Region(screen, photo)
    if not selector.exec():
        return None
    rect = selector.band.geometry()
    scale = photo.width() / selector.width()
    return photo.copy(*(round(v * scale) for v in rect.getRect()))


def preview(source):
    dialog = Panel("Review question", "Send to Gemini")
    if isinstance(source, str):
        view = QTextEdit()
        view.setReadOnly(True)
        view.setPlainText(source)
    else:
        view = QLabel()
        view.setPixmap(source.scaled(620, 420, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation))
    dialog.body.addWidget(view)
    if not dialog.run():
        return None
    if isinstance(source, str):
        return source
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not source.save(buffer, "PNG"):
        raise ValueError("Could not encode the selection.")
    return bytes(buffer.data())
