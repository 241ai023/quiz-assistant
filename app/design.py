"""Shared palette, vector controls and animated surfaces."""
import math
import re
from time import monotonic

from PySide6.QtCore import Qt, QTimer, QVariantAnimation, QRectF, QSize
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QPushButton, QWidget, QComboBox

PATHS = {
    "Down": "M6 9L12 15L18 9",
    "Clipboard": "M9 5H5V21H19V5H15 M9 3H15V7H9Z M9 12H15 M9 16H13",
    "Screenshot": "M3 9V4H8 M16 4H21V9 M21 15V20H16 M8 20H3V15 M7 9H17V15H7Z",
    "Retry": "M3 5V11H9 M3 11A9 9 0 1 1 6 19",
    "History": "M3 5V10H8 M3 10A9 9 0 1 1 5 18 M12 7V12L16 14",
    "Settings": "M3 6H8 M12 6H21 M3 18H12 M16 18H21 M3 12H14 M18 12H21 M8 4H12V8H8Z M14 10H18V14H14Z M12 16H16V20H12Z",
    "Copy": "M9 9H20V21H9Z M5 15H4V3H15V5",
    "Close": "M6 6L18 18 M6 18L18 6",
    "Minimize": "M5 12H19",
    "Maximize": "M5 5H19V19H5Z",
    "Clear": "M4 6H20 M9 6V3H15V6 M6 6L7 21H17L18 6 M10 10V17 M14 10V17",
    "Check": "M4 12L10 18L20 6",
    "Spark": "M10 3Q10 12 2 13Q10 14 10 22Q11 14 19 13Q11 12 10 3Z M19 2V8 M16 5H22",
}


def icon(name, color, size=18):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.8" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    pix.setDevicePixelRatio(2)
    return QIcon(pix)


def palette(light=False, accent="#10b981"):
    accent = accent if re.fullmatch(r"#[0-9a-fA-F]{6}", accent) else "#10b981"
    base = QColor(accent)
    bright = base.lightness() > 145
    mark = QColor(base)
    # Keep accents legible on the selected background, including custom colors.
    hue, sat, luminosity, alpha = mark.getHsl()
    mark.setHsl(hue, sat, min(luminosity, 90) if light else max(luminosity, 157))
    return dict(
        bg="#f4f6f8" if light else "#09090b", panel="#ffffff" if light else "#18181b",
        line="#dce1e6" if light else "#303035", text="#15171b" if light else "#fafafa",
        muted="#596371" if light else "#a1a1aa", accent=accent,
        ink="#071512" if bright or base.green() > 160 else "#ffffff",
        mark=mark.name(),
        tint=f"rgba({base.red()},{base.green()},{base.blue()},32)",
    )


def style(p, size=14):
    return """
    QWidget { font-family: "Segoe UI Variable", "Segoe UI", sans-serif; font-size: %(size)dpx;
        color: %(text)s; background: transparent; }
    QFrame#Shell { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 %(panel)s,
        stop:0.42 %(bg)s,stop:1 %(bg)s); border:1px solid %(line)s; border-radius:17px; }
    QDialog, QMenu, QComboBox QAbstractItemView, QToolTip { background:%(panel)s; color:%(text)s; }
    QFrame#Panel, QFrame#ModeCard, QFrame#Drawer {background:%(panel)s; border:1px solid %(line)s; border-radius:13px;}
    QFrame#ModeCard:hover, QLineEdit:focus, QPushButton:focus {border:1px solid %(accent)s;}
    QFrame#Choice, QFrame#Switch, QLineEdit, QComboBox, QSpinBox, QListWidget {
        background:%(bg)s; border:1px solid %(line)s; border-radius:9px; padding:6px; }
    QFrame#Choice, QFrame#Switch {padding:0;}
    QComboBox::drop-down {border:none; width:18px;}
    QComboBox::down-arrow {image:none; width:0; height:0;}
    QComboBox {padding-right:22px;}
    QPushButton#Segment {min-width:82px;}
    QPushButton#Flat {padding:5px;}
    QFrame#Drawer QListWidget::item {padding:8px 4px;}
    QFrame#Selected, QFrame#Banner {background:%(tint)s; border:1px solid %(accent)s; border-radius:10px;}
    QLabel#Title, QLabel#AppTitle, QLabel#DialogHeading { font-size:18px; font-weight:700; }
    QLabel#Heading {font-size:%(larger)dpx; font-weight:600;}
    QLabel#Muted, QCheckBox {color:%(muted)s; font-size:12px;}
    QLabel#Section {color:%(muted)s; font-weight:700; font-size:11px; letter-spacing:1.4px;}
    QLabel#Badge {border-radius:7px; background:%(panel)s; color:%(muted)s; font-weight:700;}
    QLabel#Picked, QPushButton:checked, QPushButton#Primary {
        background:%(accent)s; color:%(ink)s; font-weight:600; border-radius:7px;}
    QLabel#Highlight {color:%(mark)s; font-weight:700; font-size:%(larger)dpx;}
    QPushButton {background:%(panel)s; border:1px solid %(line)s; border-radius:8px;
        padding:7px 11px; font-size:13px; font-weight:500;}
    QPushButton#Flat, QPushButton#Segment:!checked {background:transparent; border:1px solid transparent;}
    QPushButton:disabled {color:%(muted)s; border-color:transparent; background:transparent;}
    QPushButton:hover, QPushButton#Flat:hover, QPushButton#Segment:!checked:hover,
    QListWidget::item:selected, QMenu::item:selected {background:%(tint)s; color:%(mark)s;}
    QMenu::item, QListWidget::item {padding:10px; border-radius:6px;}
    QScrollArea, QTextEdit {border:none;}
    QScrollBar:vertical {width:7px; background:transparent;}
    QScrollBar::handle:vertical {background:%(line)s; min-height:24px; border-radius:3px;}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0;}
    QCheckBox::indicator:checked {background:%(accent)s; border-radius:4px;}
    QCheckBox::indicator:unchecked {border:1px solid %(muted)s; border-radius:4px;}
    """ % dict(p, size=size, larger=size+2)


class Button(QPushButton):
    def __init__(self, symbol, label="", flat=False):
        super().__init__(label)
        self.symbol = symbol
        self.setAccessibleName(label or symbol)
        self.setToolTip(label or symbol)
        if flat:
            self.setObjectName("Flat")
        if not label:
            self.setFixedSize(34, 34)
        self.setIconSize(QSize(17, 17))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(155)
        self.anim.setStartValue(0.)
        self.anim.setEndValue(1.)
        self.anim.valueChanged.connect(lambda _: self.update())
        self.recolor(palette())

    def recolor(self, colors):
        self.colors = colors
        self.setIcon(icon(self.symbol, colors["text"]))

    def enterEvent(self, event):
        self.anim.setDirection(QVariantAnimation.Direction.Forward)
        self.anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.anim.setDirection(QVariantAnimation.Direction.Backward)
        self.anim.start()
        super().leaveEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.anim.currentValue() and self.isEnabled():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setOpacity(self.anim.currentValue() * .65)
            painter.setPen(QColor(self.colors["accent"]))
            painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 7, 7)
            painter.end()


class Loading(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(86)
        self.colors = palette()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.hide()

    def begin(self):
        self.started = monotonic()
        self.timer.start(33)
        self.show()

    def stop(self):
        self.timer.stop()
        self.hide()

    def paintEvent(self, event):
        elapsed = monotonic() - self.started
        x = elapsed % 1.6 / 1.6 * (self.width() + 300) - 150
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QColor(self.colors["muted"]))
        p.drawText(32, 19, f"Analyzing with Gemini    {elapsed:.1f} s")
        p.setOpacity(.65 + .35 * math.sin(elapsed * 5))
        icon("Spark", self.colors["mark"], 21).paint(p, 1, 1, 21, 21)
        p.setOpacity(1.)
        p.setPen(Qt.PenStyle.NoPen)
        for top, length, height, color in [(31, 1, 3, "accent"), (49, .92, 9, "muted"), (69, .61, 9, "muted")]:
            gradient = QLinearGradient(x - 150, 0, x + 150, 0)
            for pos, key in [(0, "line"), (.5, color), (1, "line")]:
                gradient.setColorAt(pos, QColor(self.colors[key]))
            p.setBrush(gradient)
            p.drawRoundedRect(QRectF(0, top, self.width()*length, height), 4, 4)
        p.end()


class Combo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        color = self.palette().text().color().name()
        icon("Down", color, 15).paint(painter, self.width()-19, (self.height()-15)//2, 15, 15)
        painter.end()
