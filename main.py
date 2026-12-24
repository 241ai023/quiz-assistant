import logging
from time import monotonic
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys

INSTANCE_SERVER_NAME = "ai_quiz_assistant_single_instance"


def _get_base_dir() -> Path:
    """Returns the .exe folder when packaged, or the project root during development."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _ensure_std_streams():
    """Redirects missing stdout/stderr streams in --windowed frozen builds."""
    if getattr(sys, "frozen", False):
        if sys.stdout is None:
            sys.stdout = open(os.devnull, "w", encoding="utf-8")
        if sys.stderr is None:
            sys.stderr = open(os.devnull, "w", encoding="utf-8")


class FlushingRotatingFileHandler(RotatingFileHandler):
    """Rotating file handler that flushes immediately after every log record."""

    def emit(self, record):
        super().emit(record)
        self.flush()


def setup_logger() -> logging.Logger:
    """Configures a rotating log file next to the app/.exe."""
    log_path = _get_base_dir() / "quiz_assistant.log"
    logger = logging.getLogger("quiz_assistant")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        handler = FlushingRotatingFileHandler(
            log_path, maxBytes=500_000, backupCount=2, encoding="utf-8"
        )
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


_ensure_std_streams()
_startup_logger = setup_logger()


def _handle_uncaught_exception(exc_type, exc_value, exc_tb):
    _startup_logger.critical("Uncaught exception", exc_info=(exc_type, exc_value, exc_tb))
    if sys.__excepthook__ is not None and sys.stderr is not None:
        sys.__excepthook__(exc_type, exc_value, exc_tb)


sys.excepthook = _handle_uncaught_exception

try:
    from PySide6.QtCore import QSettings, QTimer
    from PySide6.QtGui import QAction
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
    from app.dialogs import capture, preview, preferences
    from app.ai_client import RequestManager, GeminiClient, get_base_dir
    from app.clipboard import ClipboardWatcher
    from app.tray import SystemTrayManager, create_tray_icon
    from app.ui import MainWindow, ModeSelectorDialog, OptionPopup
except Exception:
    _startup_logger.exception("Fatal startup/import error before main() could run.")
    sys.exit(1)


def main():
    live_check = sys.argv[1:] == ["--check-live"]
    if live_check:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    logger = setup_logger()
    base_dir = get_base_dir()
    env_path = base_dir / ".env"
    logger.info(
        "Starting AI Quiz Assistant (frozen=%s, base_dir=%s, env_path=%s, env_exists=%s)...",
        getattr(sys, "frozen", False),
        base_dir,
        env_path,
        env_path.exists(),
    )

    app = QApplication(sys.argv)
    if live_check and app.platformName() != "offscreen":
        sys.exit(2)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(create_tray_icon("Q"))

    # 1. Prevent duplicate instances (if already running, wake it up and exit)
    existing_socket = QLocalSocket()
    server_name = f"quiz_check_{os.getpid()}" if live_check else INSTANCE_SERVER_NAME
    existing_socket.connectToServer(server_name)
    if existing_socket.waitForConnected(300):
        existing_socket.write(b"SHOW")
        existing_socket.flush()
        existing_socket.waitForBytesWritten(300)
        existing_socket.disconnectFromServer()
        logger.info("Second instance detected; focused existing window and exited.")
        sys.exit(0)

    QLocalServer.removeServer(server_name)
    instance_server = QLocalServer()
    instance_server.listen(server_name)

    # 2. Initialize the Gemini client
    try:
        gemini_client = GeminiClient()
        logger.info(
            "Gemini client initialized (model=%s, fallback=%s).",
            gemini_client.model,
            gemini_client.fallback_model,
        )
    except ValueError as e:
        logger.error("Configuration error: %s", e)
        instance_server.close()
        if live_check:
            sys.exit(2)
        QMessageBox.critical(None, "Configuration Error", str(e))
        sys.exit(1)

    settings = QSettings("AIQuizAssistant", "Preferences")
    # 3. Show the startup mode selector
    selector = ModeSelectorDialog()
    if live_check:
        QTimer.singleShot(0, lambda: selector._select_mode("full"))
    startup = settings.value("startup", "ask")
    if not live_check and startup in ("full", "option_only"):
        selector.selected_mode = startup
    elif selector.exec() != QDialog.DialogCode.Accepted:
        logger.info("Startup dialog closed without selecting a mode.")
        instance_server.close()
        sys.exit(0)

    selected_mode = selector.selected_mode
    logger.info("Selected startup mode: %s", selected_mode)

    # Load saved user preferences
    popup_enabled = settings.value("popup_enabled", True, type=bool)
    popup_duration_ms = settings.value("popup_duration_ms", 4000, type=int)
    valid_durations = {ms for _, ms in SystemTrayManager.DURATION_OPTIONS}
    if popup_duration_ms not in valid_durations:
        popup_duration_ms = 4000

    # 4. Create UI, tray, clipboard watcher, and floating pop-up
    window = MainWindow(
        mode=selected_mode,
        popup_enabled=popup_enabled,
        popup_duration_ms=popup_duration_ms,
    )
    tray = SystemTrayManager(
        initial_mode=selected_mode,
        popup_enabled=popup_enabled,
        popup_duration_ms=popup_duration_ms,
    )
    clipboard_watcher = ClipboardWatcher()
    option_popup = OptionPopup()
    tray.show()

    notified_minimize = False
    manager = RequestManager(gemini_client)
    history = []
    started = 0.0
    retention = 50
    retry_source = None
    capturing = False

    def show_main_window():
        window.bring_to_front()

    def on_second_instance_attempt():
        while instance_server.hasPendingConnections():
            client_conn = instance_server.nextPendingConnection()
            if client_conn:
                client_conn.waitForReadyRead(200)
                client_conn.close()
        show_main_window()

    def on_show_last_answer():
        if not history:
            return
        if window.current_mode == "full":
            window.display_result(*history[0])
            show_main_window()
        else:
            letter = history[0][1].removeprefix("Correct Answer: ")[0]
            option_popup.show_answer(letter, duration_ms=popup_duration_ms)

    def on_tray_mode_change(new_mode: str):
        window.set_mode(new_mode)
        tray.set_status_icon("Q")
        logger.info("Mode switched from tray to: %s", new_mode)

    def on_window_mode_change(new_mode: str):
        tray.sync_mode(new_mode)
        tray.set_status_icon("Q")
        logger.info("Mode switched from window to: %s", new_mode)

    def on_popup_enabled_changed(enabled: bool):
        nonlocal popup_enabled
        popup_enabled = enabled
        settings.setValue("popup_enabled", enabled)
        window.set_popup_enabled(enabled)
        tray.sync_popup_enabled(enabled)
        if not enabled:
            option_popup.hide()
        logger.info("Option-Only pop-up notifications %s.", "enabled" if enabled else "disabled")

    def on_popup_duration_changed(duration_ms: int):
        nonlocal popup_duration_ms
        popup_duration_ms = duration_ms
        settings.setValue("popup_duration_ms", duration_ms)
        window.set_popup_duration(duration_ms)
        tray.sync_popup_duration(duration_ms)
        logger.info("Option-Only pop-up duration set to %d ms.", duration_ms)

    def on_minimized_to_tray():
        nonlocal notified_minimize
        if not notified_minimize:
            tray.notify(
                "AI Quiz Assistant",
                "Still running in the background. Right-click the tray icon to quit.",
            )
            notified_minimize = True

    def sync_monitoring():
        manual = not settings.value("automatic", True, type=bool)
        paused = tray.pause_action.isChecked()
        clipboard_watcher.set_paused(manual or paused or capturing)
        status = "manual" if manual else "listening"
        if manager.worker:
            status = "thinking"
        window.set_status("paused" if paused else status)
        window.question_box.setPlaceholderText(
            "Choose Clipboard or Screenshot to review a question." if manual or paused
            else "Copy a quiz question to send it to Gemini, or use Clipboard to preview."
        )

    def apply_models():
        gemini_client.model = settings.value("model", gemini_client.model)
        gemini_client.fallback_model = settings.value("fallback", gemini_client.fallback_model)

    def appearance():
        nonlocal retention
        retention = settings.value("retention", 50, type=int)
        if retention not in (0, 10, 25, 50):
            retention = 50
        gemini_client.cache_enabled = bool(retention)
        del history[retention:]
        window.drawer.hide()
        window.drawer.items = history.copy()
        window.drawer.refresh()
        enable("History", bool(history))
        tray.last_answer_action.setEnabled(bool(history))
        if not retention:
            manager.clear_cache()
        window.apply_theme(settings.value("theme", "dark") == "light",
                           settings.value("accent", "#10b981"),
                           max(12, min(18, settings.value("font_size", 14, type=int))))
        app.quiz_palette = window.colors
        option_popup.corner = settings.value("corner", "Bottom right")
        from app.design import palette, style
        tray.menu.setStyleSheet(style(window.colors))
        option_popup.accent = palette(False, window.colors["accent"])["mark"]

    def configure():
        if preferences(settings, gemini_client):
            appearance()
            on_popup_enabled_changed(settings.value("popup_enabled", True, type=bool))
            on_popup_duration_changed(settings.value("popup_duration_ms", 4000, type=int))
            sync_monitoring()
            if not manager.worker:
                apply_models()
                gemini_client.clear_cache()

    def enable(name, enabled):
        window.tools[name].setEnabled(enabled)
        actions[name].setEnabled(enabled)

    def show_history():
        show_main_window()
        window.drawer.reveal(history)

    def clear_history():
        history.clear()
        window.drawer.items.clear()
        window.drawer.refresh()
        window.drawer.hide()
        enable("History", False)
        tray.last_answer_action.setEnabled(False)
        window.clear_display()
        manager.clear_cache()

    window.drawer.cleared.connect(clear_history)
    window.drawer.chosen.connect(window.display_result)

    def on_answer_ready(question, answer, mode):
        nonlocal retry_source
        retry_source = None
        apply_models()
        window.update_stats(monotonic() - started, gemini_client.last_cached)
        if retention:
            history.insert(0, (question, answer))
            del history[retention:]
            enable("History", True)
            tray.enable_last_answer()
            if window.drawer.isVisible():
                window.drawer.items = history.copy()
                window.drawer.refresh()
        sync_monitoring()
        window.display_result(question, answer)
        letter = answer.removeprefix("Correct Answer: ")[0]
        if window.current_mode == "full":
            tray.set_status_icon("Q")
            show_main_window()
        else:
            tray.set_status_icon(letter, bg_color="#a6e3a1")
            if popup_enabled:
                option_popup.show_answer(letter, duration_ms=popup_duration_ms)

    def on_ai_error(short_error, detailed_error):
        apply_models()
        logger.error("AI request failed (%s)", short_error)
        clipboard_watcher.allow_retry()
        enable("Retry", True)
        tray.set_status_icon("!", bg_color="#f38ba8")
        if not tray.pause_action.isChecked():
            window.set_status("error")
        window.display_error(detailed_error)
        if window.current_mode == "option_only" and popup_enabled:
            option_popup.show_error(short_error, duration_ms=popup_duration_ms)

    def submit(source):
        nonlocal retry_source, started
        if not source or manager.closing:
            return
        started = monotonic()
        retry_source = source
        enable("Retry", False)
        mode = window.current_mode
        if not tray.pause_action.isChecked():
            window.set_status("thinking")
        window.display_result(source if isinstance(source, str) else "Screenshot", "Thinking...")
        option_popup.hide()
        if mode == "full":
            show_main_window()
        else:
            tray.set_status_icon("...", bg_color="#f9e2af")
        manager.submit(source, mode)

    def manual_input(screenshot=False):
        nonlocal capturing
        visible = window.isVisible() and not window.isMinimized()
        if screenshot:
            capturing = True
            enable("Screenshot", False)
            clipboard_watcher.set_paused(True)
            window.hide()
            option_popup.hide()

        def review():
            nonlocal capturing
            try:
                if manager.closing:
                    return
                source = capture() if screenshot else clipboard_watcher.read_question()
                if source is not None:
                    submit(preview(source))
                elif not screenshot:
                    QMessageBox.information(window, "Clipboard", "Copy one question with 2 to 5 choices.")
            except ValueError as exc:
                QMessageBox.warning(window, "Capture failed", str(exc))
            finally:
                if screenshot and not manager.closing:
                    capturing = False
                    enable("Screenshot", True)
                    sync_monitoring()
                    if visible:
                        show_main_window()

        if screenshot:
            QTimer.singleShot(250, review)
        else:
            review()

    actions = {}
    for name, callback in {
        "Clipboard": lambda: manual_input(False),
        "Screenshot": lambda: manual_input(True),
        "Retry": lambda: submit(retry_source),
        "History": show_history,
        "Settings": configure,
    }.items():
        button = window.tools[name]
        button.clicked.connect(callback)
        action = QAction(name, tray.menu)
        tray.menu.insertAction(tray.quit_action, action)
        action.triggered.connect(button.click)
        actions[name] = action
    tray.menu.insertSeparator(tray.quit_action)
    enable("Retry", False)
    appearance()
    apply_models()
    sync_monitoring()
    manager.answered.connect(on_answer_ready)
    manager.failed.connect(on_ai_error)
    manager.stopped.connect(app.quit)

    def quit_app():
        clipboard_watcher.set_paused(True)
        instance_server.close()
        option_popup.hide()
        window.prepare_for_quit()
        window.hide()
        tray.hide()
        manager.shutdown()

    instance_server.newConnection.connect(on_second_instance_attempt)

    tray.show_window_requested.connect(show_main_window)
    tray.show_last_answer_requested.connect(on_show_last_answer)
    tray.mode_changed.connect(on_tray_mode_change)
    tray.popup_enabled_changed.connect(on_popup_enabled_changed)
    tray.popup_duration_changed.connect(on_popup_duration_changed)
    tray.pause_toggled.connect(lambda _: sync_monitoring())
    tray.quit_requested.connect(quit_app)

    window.mode_changed.connect(on_window_mode_change)
    window.popup_enabled_changed.connect(on_popup_enabled_changed)
    window.popup_duration_changed.connect(on_popup_duration_changed)
    window.minimized_to_tray.connect(on_minimized_to_tray)
    window.answer_copied.connect(clipboard_watcher.ignore_text)

    clipboard_watcher.question_detected.connect(submit)

    # 5. Startup visibility depends on the chosen mode
    if selected_mode == "full":
        window.show()

    if live_check:
        from app.live_check import LiveCheck
        check = LiveCheck(app, window, tray, manager, clipboard_watcher, logger)
        check.start()
    code = app.exec()
    sys.exit(1 if live_check and not check.passed else code)


if __name__ == "__main__":
    main()
