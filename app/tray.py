from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

# Maps status colors to 3-stop diagonal gradients: (top_left, mid, bottom_right, text_color)
ICON_GRADIENTS = {
    "#89b4fa": ("#6d3be8", "#2d6ee8", "#06d6dc", "#ffffff"),  # Brand: Purple -> Royal Blue -> Cyan
    "#a6e3a1": ("#059669", "#10b981", "#34d399", "#ffffff"),  # Answer ready: Emerald
    "#f9e2af": ("#d97706", "#f59e0b", "#fbbf24", "#ffffff"),  # Thinking: Amber
    "#f38ba8": ("#be123c", "#e11d48", "#fb7185", "#ffffff"),  # Error: Rose
    "#585b70": ("#334155", "#475569", "#64748b", "#cbd5e1"),  # Paused: Slate
}


def _build_sparkle_path(cx: float, cy: float, radius: float, waist: float = 0.14) -> QPainterPath:
    """Builds a sharp 4-point concave AI sparkle star path."""
    k = radius * waist
    path = QPainterPath()
    path.moveTo(cx, cy - radius)
    path.quadTo(cx + k, cy - k, cx + radius, cy)
    path.quadTo(cx + k, cy + k, cx, cy + radius)
    path.quadTo(cx - k, cy + k, cx - radius, cy)
    path.quadTo(cx - k, cy - k, cx, cy - radius)
    path.closeSubpath()
    return path


def _build_ring_path(cx: float, cy: float, outer_r: float, inner_r: float) -> QPainterPath:
    """Builds a hollow circular ring path using Even-Odd fill."""
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.OddEvenFill)
    path.addEllipse(QRectF(cx - outer_r, cy - outer_r, outer_r * 2, outer_r * 2))
    path.addEllipse(QRectF(cx - inner_r, cy - inner_r, inner_r * 2, inner_r * 2))
    return path


def _build_tail_path(px, py) -> QPainterPath:
    """Builds the sleek curved tail swooping from inside the Q ring into the sparkle."""
    path = QPainterPath()
    path.moveTo(px(0.475), py(0.545))
    path.cubicTo(
        px(0.585), py(0.525),
        px(0.665), py(0.585),
        px(0.715), py(0.685),
    )
    path.lineTo(px(0.680), py(0.725))
    path.cubicTo(
        px(0.625), py(0.645),
        px(0.565), py(0.575),
        px(0.475), py(0.545),
    )
    path.closeSubpath()
    return path


def render_brand_pixmap(
    size: int = 64,
    label: str = "Q",
    bg_color: str = "#89b4fa",
    text_color: str = "#ffffff",
) -> QPixmap:
    """Renders the redesigned Q + AI Sparkle squircle logo with transparent corners."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    c1, c2, c3, mapped_text = ICON_GRADIENTS.get(
        bg_color, (bg_color, bg_color, bg_color, text_color)
    )

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    # Squircle container (transparent outside this bounds)
    margin = size * 0.045
    w = size - 2 * margin
    rect = QRectF(margin, margin, w, w)
    corner_radius = w * 0.27

    def px(nx: float) -> float:
        return margin + nx * w

    def py(ny: float) -> float:
        return margin + ny * w

    # 1. Diagonal 3-stop gradient fill (Deep Purple -> Royal Blue -> Bright Cyan)
    bg_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    bg_grad.setColorAt(0.0, QColor(c1))
    bg_grad.setColorAt(0.50, QColor(c2))
    bg_grad.setColorAt(1.0, QColor(c3))

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(bg_grad)
    painter.drawRoundedRect(rect, corner_radius, corner_radius)

    # 2. Translucent glass-like beveled rim
    sheen = QLinearGradient(rect.topLeft(), QPointF(rect.left() + w * 0.45, rect.top() + w * 0.55))
    sheen.setColorAt(0.0, QColor(255, 255, 255, 52))
    sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.setBrush(sheen)
    painter.drawRoundedRect(rect, corner_radius, corner_radius)

    rim_width = max(1.0, size * 0.022)
    rim_grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    rim_grad.setColorAt(0.0, QColor(255, 255, 255, 145))
    rim_grad.setColorAt(0.5, QColor(220, 235, 255, 85))
    rim_grad.setColorAt(1.0, QColor(180, 250, 255, 130))
    painter.setPen(QPen(rim_grad, rim_width))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    inset = rim_width / 2.0
    painter.drawRoundedRect(rect.adjusted(inset, inset, -inset, -inset), corner_radius, corner_radius)

    # Inner subtle glass bevel line (shown at 32px+ for crispness)
    if size >= 32:
        inner_inset = rim_width * 1.4
        painter.setPen(QPen(QColor(255, 255, 255, 38), max(1.0, size * 0.01)))
        painter.drawRoundedRect(
            rect.adjusted(inner_inset, inner_inset, -inner_inset, -inner_inset),
            max(1.0, corner_radius - inner_inset),
            max(1.0, corner_radius - inner_inset),
        )

    # 3. Foreground Symbol
    if label == "Q":
        qcx, qcy = px(0.465), py(0.465)
        r_outer = w * 0.31
        r_inner = w * 0.185
        scx, scy = px(0.715), py(0.715)
        sr = w * (0.205 if size < 32 else 0.195)

        ring_path = _build_ring_path(qcx, qcy, r_outer, r_inner)
        tail_path = _build_tail_path(px, py)
        sparkle_path = _build_sparkle_path(scx, scy, sr, waist=0.14)

        # 3a. Soft layered drop shadow for depth (32px+)
        if size >= 32:
            for step, alpha in ((3, 18), (2, 26), (1, 34)):
                dx = size * 0.008 * step
                dy = size * 0.013 * step
                painter.save()
                painter.translate(dx, dy)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(10, 20, 60, alpha))
                painter.drawPath(ring_path)
                painter.drawPath(tail_path)
                painter.drawPath(sparkle_path)
                painter.restore()

        # 3b. Bold white "Q" ring with subtle layered bevel shading
        ring_grad = QLinearGradient(
            QPointF(qcx - r_outer, qcy - r_outer),
            QPointF(qcx + r_outer, qcy + r_outer),
        )
        ring_grad.setColorAt(0.0, QColor("#ffffff"))
        ring_grad.setColorAt(0.65, QColor("#f1f5fb"))
        ring_grad.setColorAt(1.0, QColor("#d7e3f3"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(ring_grad)
        painter.drawPath(ring_path)

        if size >= 32:
            # Stepped inner bevel band matching the terraced shading in the redesign
            r_mid = (r_outer + r_inner) * 0.5
            bevel_band = _build_ring_path(qcx, qcy, r_mid + w * 0.015, r_inner + w * 0.018)
            bevel_grad = QLinearGradient(
                QPointF(qcx - r_mid, qcy - r_mid),
                QPointF(qcx + r_mid, qcy + r_mid),
            )
            bevel_grad.setColorAt(0.0, QColor(195, 210, 232, 95))
            bevel_grad.setColorAt(0.5, QColor(255, 255, 255, 50))
            bevel_grad.setColorAt(1.0, QColor(170, 192, 222, 110))
            painter.setBrush(bevel_grad)
            painter.drawPath(bevel_band)

            # Crisp inner rim highlight
            painter.setPen(QPen(QColor(255, 255, 255, 190), max(1.0, size * 0.008)))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QRectF(qcx - r_inner, qcy - r_inner, r_inner * 2, r_inner * 2))

        # 3c. Sleek curved tail swooping into the sparkle
        if size >= 32:
            painter.save()
            painter.translate(size * 0.006, size * 0.010)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(15, 30, 75, 40))
            painter.drawPath(tail_path)
            painter.restore()

        tail_grad = QLinearGradient(QPointF(px(0.475), py(0.545)), QPointF(scx, scy))
        tail_grad.setColorAt(0.0, QColor("#ffffff"))
        tail_grad.setColorAt(1.0, QColor("#e3edf9"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(tail_grad)
        painter.drawPath(tail_path)

        # 3d. Sharp 4-point AI sparkle star
        star_grad = QLinearGradient(QPointF(scx - sr, scy - sr), QPointF(scx + sr, scy + sr))
        star_grad.setColorAt(0.0, QColor("#ffffff"))
        star_grad.setColorAt(0.7, QColor("#eef6ff"))
        star_grad.setColorAt(1.0, QColor("#cfe5f7"))
        painter.setBrush(star_grad)
        painter.drawPath(sparkle_path)

        # Soft cyan radial glow at the star's center
        glow_r = sr * 0.65
        glow = QRadialGradient(QPointF(scx, scy), glow_r)
        glow.setColorAt(0.0, QColor(34, 211, 238, 175))
        glow.setColorAt(0.55, QColor(6, 182, 212, 70))
        glow.setColorAt(1.0, QColor(6, 182, 212, 0))
        painter.setBrush(glow)
        painter.drawEllipse(QRectF(scx - glow_r, scy - glow_r, glow_r * 2, glow_r * 2))

        # Glowing cyan diamond center + bright core
        cyan_diamond = _build_sparkle_path(scx, scy, sr * (0.56 if size < 32 else 0.48), waist=0.18)
        cyan_grad = QLinearGradient(
            QPointF(scx - sr * 0.45, scy - sr * 0.45),
            QPointF(scx + sr * 0.45, scy + sr * 0.45),
        )
        cyan_grad.setColorAt(0.0, QColor("#67e8f9"))
        cyan_grad.setColorAt(1.0, QColor("#06b6d4"))
        painter.setBrush(cyan_grad)
        painter.drawPath(cyan_diamond)

        core_diamond = _build_sparkle_path(scx, scy, sr * 0.24, waist=0.22)
        painter.setBrush(QColor("#ecfeff"))
        painter.drawPath(core_diamond)
    else:
        painter.setPen(QColor(mapped_text))
        font_size = int(size * (0.48 if len(label) == 1 else 0.34))
        font = QFont("Segoe UI", font_size, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, label)

    painter.end()
    return pixmap


def create_tray_icon(
    label: str = "Q", bg_color: str = "#89b4fa", text_color: str = "#ffffff"
) -> QIcon:
    """Builds a multi-size QIcon so the taskbar, window, and tray all look crisp."""
    icon = QIcon()
    for sz in (16, 32, 48, 64, 128, 256):
        icon.addPixmap(
            render_brand_pixmap(sz, label=label, bg_color=bg_color, text_color=text_color)
        )
    return icon


class SystemTrayManager(QSystemTrayIcon):
    """Manages the Windows system tray icon and its right-click menu."""

    show_window_requested = Signal()
    show_last_answer_requested = Signal()
    mode_changed = Signal(str)
    popup_enabled_changed = Signal(bool)
    popup_duration_changed = Signal(int)
    pause_toggled = Signal(bool)
    quit_requested = Signal()

    DURATION_OPTIONS = [
        ("2 seconds", 2000),
        ("4 seconds", 4000),
        ("6 seconds", 6000),
        ("8 seconds", 8000),
        ("10 seconds", 10000),
    ]

    def __init__(
        self,
        initial_mode: str = "full",
        popup_enabled: bool = True,
        popup_duration_ms: int = 4000,
        parent=None,
    ):
        super().__init__(parent)
        self.setIcon(create_tray_icon("Q"))
        self.setToolTip("AI Quiz Assistant")

        self.menu = QMenu()

        # 1. Window & Last Answer actions
        self.show_action = QAction("Open Window", self.menu)
        self.show_action.triggered.connect(self.show_window_requested.emit)
        self.menu.addAction(self.show_action)

        self.last_answer_action = QAction("Show Last Answer", self.menu)
        self.last_answer_action.setEnabled(False)
        self.last_answer_action.triggered.connect(self.show_last_answer_requested.emit)
        self.menu.addAction(self.last_answer_action)

        self.menu.addSeparator()

        # 2. Mode selection
        mode_group = QActionGroup(self.menu)
        mode_group.setExclusive(True)

        self.full_mode_action = QAction("Full Answer Mode", self.menu, checkable=True)
        self.full_mode_action.triggered.connect(lambda: self.mode_changed.emit("full"))

        self.option_mode_action = QAction("Option-Only Mode", self.menu, checkable=True)
        self.option_mode_action.triggered.connect(lambda: self.mode_changed.emit("option_only"))

        mode_group.addAction(self.full_mode_action)
        mode_group.addAction(self.option_mode_action)
        self.menu.addAction(self.full_mode_action)
        self.menu.addAction(self.option_mode_action)

        self.menu.addSeparator()

        # 3. Option-Only pop-up settings (On/Off + Duration submenu)
        self.popup_toggle_action = QAction("Enable Option Pop-up", self.menu, checkable=True)
        self.popup_toggle_action.toggled.connect(self._on_popup_toggled)
        self.menu.addAction(self.popup_toggle_action)

        self.duration_menu = QMenu("Pop-up Duration", self.menu)
        duration_group = QActionGroup(self.duration_menu)
        duration_group.setExclusive(True)
        self.duration_actions: dict[int, QAction] = {}

        for label, ms in self.DURATION_OPTIONS:
            action = QAction(label, self.duration_menu, checkable=True)
            action.triggered.connect(lambda _checked=False, d=ms: self.popup_duration_changed.emit(d))
            duration_group.addAction(action)
            self.duration_menu.addAction(action)
            self.duration_actions[ms] = action

        self.menu.addMenu(self.duration_menu)

        self.menu.addSeparator()

        # 4. Pause / Resume toggle
        self.pause_action = QAction("Pause Listening", self.menu, checkable=True)
        self.pause_action.toggled.connect(self._on_pause_toggled)
        self.menu.addAction(self.pause_action)

        self.menu.addSeparator()

        # 5. Quit action
        self.quit_action = QAction("Quit", self.menu)
        self.quit_action.triggered.connect(self.quit_requested.emit)
        self.menu.addAction(self.quit_action)

        self.setContextMenu(self.menu)
        self.activated.connect(self._on_tray_activated)

        # Sync initial states
        self.sync_mode(initial_mode)
        self.sync_popup_enabled(popup_enabled)
        self.sync_popup_duration(popup_duration_ms)

    def _on_popup_toggled(self, enabled: bool):
        self.duration_menu.setEnabled(enabled)
        self.popup_enabled_changed.emit(enabled)

    def sync_popup_enabled(self, enabled: bool):
        """Keeps the tray pop-up toggle in sync with the main window."""
        self.popup_toggle_action.blockSignals(True)
        self.popup_toggle_action.setChecked(enabled)
        self.popup_toggle_action.blockSignals(False)
        self.duration_menu.setEnabled(enabled)

    def sync_popup_duration(self, duration_ms: int):
        """Keeps the tray duration checkmark in sync with the main window."""
        action = self.duration_actions.get(duration_ms)
        if action:
            action.blockSignals(True)
            action.setChecked(True)
            action.blockSignals(False)

    def enable_last_answer(self):
        """Enables the 'Show Last Answer' menu item once an answer exists."""
        self.last_answer_action.setEnabled(True)

    def _refresh_tooltip(self):
        """Updates the hover tooltip while respecting the paused state."""
        if self.pause_action.isChecked():
            self.setToolTip("AI Quiz Assistant (Paused)")
        elif self.full_mode_action.isChecked():
            self.setToolTip("AI Quiz Assistant (Full Answer Mode)")
        else:
            self.setToolTip("AI Quiz Assistant (Option-Only Mode)")

    def set_status_icon(
        self, label: str = "Q", bg_color: str = "#89b4fa", text_color: str = "#ffffff"
    ):
        """Updates the tray icon unless listening is currently paused."""
        if self.pause_action.isChecked():
            return
        self.setIcon(create_tray_icon(label, bg_color=bg_color, text_color=text_color))

    def sync_mode(self, mode: str):
        """Keeps the tray menu checkmarks and tooltip in sync with the active mode."""
        if mode == "full":
            self.full_mode_action.setChecked(True)
        else:
            self.option_mode_action.setChecked(True)
        self._refresh_tooltip()

    def _on_pause_toggled(self, is_paused: bool):
        if is_paused:
            self.setIcon(create_tray_icon("Q", bg_color="#585b70", text_color="#cbd5e1"))
        else:
            self.setIcon(create_tray_icon("Q"))
        self._refresh_tooltip()
        self.pause_toggled.emit(is_paused)

    def _on_tray_activated(self, reason):
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.show_window_requested.emit()

    def notify(self, title: str, message: str, duration_ms: int = 3000):
        """Displays a quick Windows tray notification."""
        self.showMessage(title, message, self.icon(), duration_ms)
