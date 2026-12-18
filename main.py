import logging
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
    from PySide6.QtCore import QSettings
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
    from app.ai_client import AIWorker, GeminiClient, get_base_dir
    from app.clipboard import ClipboardWatcher
    from app.tray import SystemTrayManager, create_tray_icon
    from app.ui import MainWindow, ModeSelectorDialog, OptionPopup
except Exception:
    _startup_logger.exception("Fatal startup/import error before main() could run.")
    sys.exit(1)


def main():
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
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(create_tray_icon("Q"))

    # 1. Prevent duplicate instances (if already running, wake it up and exit)
    existing_socket = QLocalSocket()
    existing_socket.connectToServer(INSTANCE_SERVER_NAME)
    if existing_socket.waitForConnected(300):
        existing_socket.write(b"SHOW")
        existing_socket.flush()
        existing_socket.waitForBytesWritten(300)
        existing_socket.disconnectFromServer()
        logger.info("Second instance detected; focused existing window and exited.")
        sys.exit(0)

    QLocalServer.removeServer(INSTANCE_SERVER_NAME)
    instance_server = QLocalServer()
    instance_server.listen(INSTANCE_SERVER_NAME)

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
        QMessageBox.critical(None, "Configuration Error", str(e))
        sys.exit(1)

    # 3. Show the startup mode selector
    selector = ModeSelectorDialog()
    if selector.exec() != QDialog.DialogCode.Accepted:
        logger.info("Startup dialog closed without selecting a mode.")
        instance_server.close()
        sys.exit(0)

    selected_mode = selector.selected_mode
    logger.info("Selected startup mode: %s", selected_mode)

    # Load saved user preferences
    settings = QSettings("AIQuizAssistant", "Preferences")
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
    active_workers = []
    latest_request_id = 0
    last_answer = None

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
        if not last_answer:
            return
        if window.current_mode == "full":
            show_main_window()
        else:
            headline, _ = window._split_answer_and_explanation(last_answer)
            popup_text = headline or last_answer.splitlines()[0]
            option_popup.show_answer(popup_text, duration_ms=popup_duration_ms)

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

    def on_pause_toggled(is_paused: bool):
        clipboard_watcher.set_paused(is_paused)
        window.set_status("paused" if is_paused else "listening")

    def on_answer_ready(request_id: int, question: str, answer: str, mode: str):
        nonlocal last_answer
        if request_id != latest_request_id:
            return

        last_answer = answer
        tray.enable_last_answer()
        logger.info("Answer received (mode=%s, chars=%d).", mode, len(answer))
        window.set_status("listening")

        if mode == "full":
            window.display_result(question, answer)
            tray.set_status_icon("Q")
            show_main_window()
        else:
            window.display_result(question, answer)
            if len(answer) == 1 and answer.upper() in ("A", "B", "C", "D", "E"):
                tray.set_status_icon(answer.upper(), bg_color="#a6e3a1")
            else:
                tray.set_status_icon("Q")
            if popup_enabled:
                option_popup.show_answer(answer, duration_ms=popup_duration_ms)

    def on_ai_error(request_id: int, short_error: str, detailed_error: str):
        if request_id != latest_request_id:
            return

        logger.error("AI error (%s): %s", short_error, detailed_error)
        tray.set_status_icon("!", bg_color="#f38ba8")
        window.set_status("error")

        if window.current_mode == "full":
            window.display_error(detailed_error)
        else:
            if popup_enabled:
                option_popup.show_error(short_error, duration_ms=popup_duration_ms)

    def on_question_detected(question_text: str):
        nonlocal latest_request_id
        latest_request_id += 1
        req_id = latest_request_id
        mode = window.current_mode
        logger.info("Question detected (mode=%s, chars=%d).", mode, len(question_text))
        window.set_status("thinking")

        if mode == "full":
            window.display_result(question_text, "Thinking...")
            show_main_window()
        else:
            tray.set_status_icon("...", bg_color="#f9e2af")

        worker = AIWorker(req_id, gemini_client, question_text, mode)
        worker.answer_ready.connect(on_answer_ready)
        worker.error_occurred.connect(on_ai_error)
        worker.finished.connect(
            lambda: active_workers.remove(worker) if worker in active_workers else None
        )
        active_workers.append(worker)
        worker.start()

    def quit_app():
        logger.info("Shutting down AI Quiz Assistant.")
        for worker in list(active_workers):
            try:
                worker.answer_ready.disconnect()
                worker.error_occurred.disconnect()
            except (RuntimeError, TypeError):
                pass
            if not worker.wait(1500):
                worker.terminate()
                worker.wait(500)
        instance_server.close()
        option_popup.hide()
        window.prepare_for_quit()
        tray.hide()
        app.quit()

    instance_server.newConnection.connect(on_second_instance_attempt)

    tray.show_window_requested.connect(show_main_window)
    tray.show_last_answer_requested.connect(on_show_last_answer)
    tray.mode_changed.connect(on_tray_mode_change)
    tray.popup_enabled_changed.connect(on_popup_enabled_changed)
    tray.popup_duration_changed.connect(on_popup_duration_changed)
    tray.pause_toggled.connect(on_pause_toggled)
    tray.quit_requested.connect(quit_app)

    window.mode_changed.connect(on_window_mode_change)
    window.popup_enabled_changed.connect(on_popup_enabled_changed)
    window.popup_duration_changed.connect(on_popup_duration_changed)
    window.minimized_to_tray.connect(on_minimized_to_tray)
    window.answer_copied.connect(clipboard_watcher.ignore_text)

    clipboard_watcher.question_detected.connect(on_question_detected)

    # 5. Startup visibility depends on the chosen mode
    if selected_mode == "full":
        window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()