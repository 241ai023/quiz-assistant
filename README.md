# AI Quiz Assistant

A lightweight Windows desktop assistant powered by **PySide6** and the **Google Gemini API**. Copy any quiz question to your clipboard (`Ctrl+C`) and get instant answers—either inside a sleek frosted-glass window with full explanations or silently via a non-focus-stealing corner badge and system tray icon.

---

## Features

- **Automatic Clipboard Monitoring:** Listens for `Ctrl+C` events with a 50ms debounce to avoid clipboard lock collisions with browsers and PDF readers, filtering out short snippets, single URLs, and oversized text (> 2,500 characters).
- **Two Answer Modes:**
  - **Full Answer Mode:** Displays the detected question, a highlighted **Correct Answer** banner with one-click **Copy Answer** (protected against re-triggering the watcher), and a concise explanation inside a frameless dark glassmorphism window.
  - **Option-Only Mode:** Runs quietly in the Windows system tray and shows only the answer letter (`A`–`E`) in a floating, always-on-top corner pop-up with a fade animation and countdown bar—without stealing focus.
- **Customizable Pop-up Preferences:** Toggle Option-Only pop-ups on/off and choose display durations (`2s`, `4s`, `6s`, `8s`, `10s`) from either the main window footer or the system tray menu. Settings persist automatically via `QSettings`.
- **Rich System Tray Integration:**
  - Dynamic vector-rendered status icons: brand `Q` (idle), amber `...` (thinking), emerald `A`–`E` (answer ready), rose `!` (error), and slate `Q` (paused).
  - Right-click menu for **Open Window**, **Show Last Answer**, mode switching, pop-up settings, **Pause Listening**, and **Quit**.
- **Fast & Resilient AI Pipeline:**
  - Non-blocking background `QThread` (`AIWorker`) with request IDs to discard stale replies if you copy quickly.
  - In-memory response caching per `(question, mode)` for instant repeat lookups.
  - Automatic socket reset + retry on transient disconnects, plus automatic fallback to `GEMINI_FALLBACK_MODEL` on `503` / high-demand errors.
- **Single-Instance Protection & Logging:** Launching the app a second time wakes the existing window instead of creating duplicate tray icons, and runtime events/errors are written to a rotating `quiz_assistant.log`.

---

## Project Structure

```text
quiz-assistant/
├── app/
│   ├── __init__.py       # Package marker
│   ├── ai_client.py      # Gemini API client, caching, retries, fallback & AIWorker thread
│   ├── clipboard.py      # Debounced clipboard watcher & quiz-question heuristic filter
│   ├── tray.py           # Vector squircle icon renderer & SystemTrayManager menu
│   └── ui.py             # Hybrid glassmorphism ModeSelectorDialog, MainWindow & OptionPopup
├── tests/
│   ├── __init__.py
│   ├── test_ai_client.py # Unit tests for GeminiClient caching, fallback & error mapping
│   ├── test_clipboard.py # Unit tests for clipboard cleaning & question filtering
│   └── test_ui.py        # Unit tests for UI parsing, pop-up sizing & tray pause state
├── .env.example          # Environment variable template
├── .gitignore            # Excludes venv, .env, build artifacts, and local logs
├── icon.ico              # Multi-resolution Windows application icon
├── main.py               # Application entry point, single-instance server & signal wiring
├── make_icon.py          # Helper script to regenerate multi-resolution icon.ico
├── requirements.txt      # Python dependencies
└── README.md
```

---

## Installation

### Prerequisites

- **Windows 10 / 11** (recommended for native tray and foreground window support)
- **Python 3.10+**
- A **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/)

### Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/241ai023/quiz-assistant.git
   cd quiz-assistant
   ```

2. **Create and activate a virtual environment:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy `.env.example` to `.env` in the project root and add your Gemini API key:
   ```powershell
   copy .env.example .env
   ```
   Edit `.env`:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   GEMINI_MODEL=gemini-4-hydrogen
   GEMINI_FALLBACK_MODEL=gemini-3.8-flash
   ```
   - `GEMINI_API_KEY` *(required)*: Your Google Gemini API key.
   - `GEMINI_MODEL` *(optional)*: Primary model name (defaults to `gemini-4-hydrogen`).
   - `GEMINI_FALLBACK_MODEL` *(optional)*: Fallback model used automatically when the primary model is busy or unavailable (defaults to `gemini-3.8-flash`).

---

## Usage

1. **Start the assistant:**
   ```powershell
   python main.py
   ```
2. **Select a startup mode:**
   - **Full Answer Mode:** Opens the glass window immediately.
   - **Option-Only Mode:** Minimizes silently to the system tray.
3. **Copy a quiz question (`Ctrl+C`):**
   - Multiple-choice questions with options (`A`–`E`, `1`–`5`, bullets, or unlabeled multi-line choices) between 20 and 2,500 characters are automatically detected. Unlabeled options are automatically assigned `A` through `E` in order.
   - Standalone questions without options (e.g., `"What is the capital of India?"`), single URLs, short selections, and oversized code/document copies are ignored.
4. **Manage from the window or system tray:**
   - Switch between **Full Answer** and **Option Only** anytime from the top segmented toggle or tray menu.
   - Click **Copy Answer** in the answer banner to copy the answer without re-triggering Gemini.
   - Close (`×`) the main window to hide it back to the tray; right-click the tray icon and choose **Quit** to exit completely.
   - Use **Show Last Answer** in the tray menu to re-display the most recent result.

---

## Running Tests

Unit tests use Python's built-in `unittest` module and mock the Gemini API so they run offline:

```powershell
python -m unittest discover -s tests -v
```

---

## Building a Standalone `.exe` (Optional)

If you want to package the app for Windows with PyInstaller:

1. Regenerate `icon.ico` if you customized the logo in `app/tray.py`:
   ```powershell
   python make_icon.py
   ```
2. Install PyInstaller (`pip install pyinstaller`) and build in `--onedir` mode:
   ```powershell
   pyinstaller --noconfirm --clean --onedir --windowed --icon=icon.ico --collect-data certifi --name=AIQuizAssistant main.py
   ```
3. Copy your `.env` file into `dist\AIQuizAssistant\.env` so `AIQuizAssistant.exe` can load `GEMINI_API_KEY` regardless of where it is launched from:
   ```powershell
   Copy-Item .env dist\AIQuizAssistant\.env
   ```

---

## Troubleshooting

- **`GEMINI_API_KEY not found`:** Ensure `.env` exists in the project root (or next to `AIQuizAssistant.exe`) and contains a valid `GEMINI_API_KEY`.
- **`Server Busy` / `Network Drop`:** Check your internet/VPN connection or set `GEMINI_MODEL` / `GEMINI_FALLBACK_MODEL` in `.env` to an available Gemini model.
- **Inspect Logs:** Check `quiz_assistant.log` in the application directory for detailed timestamps and error traces.
