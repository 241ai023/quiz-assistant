# AI Quiz Assistant 2.0

AI Quiz Assistant is a Windows app for practicing multiple-choice questions. Copy a question or select part of your screen. Google Gemini suggests an answer and can explain it.

Choose **Full Answer** to see the question, the selected choice, and an explanation. Choose **Option Only** to see just the letter in a small pop-up and on the tray icon.

**[Download for Windows x64 (ZIP)](https://github.com/by-shafan/quiz-assistant/releases/download/v2.0/AIQuizAssistant-v2.0-Windows-x64.zip)** · **[Download the user manual (PDF)](https://github.com/by-shafan/quiz-assistant/releases/download/v2.0/AI-Quiz-Assistant-v2.0-User-Manual.pdf)**

> **Before you start**
>
> The app sends copied text to Gemini automatically when it looks like a quiz question. It can mistake other text for a question. To review each question first, open **Settings → General**, turn off **Automatically send detected questions to Gemini**, and select **Save changes**.

[Set up the app](#set-up-the-app) · [Try a question](#try-a-question) · [Settings](#settings) · [Troubleshooting](#troubleshooting) · [For developers](#for-developers)

![Full Answer mode showing a practice question about a train, four choices, and an explanation of the highlighted answer](docs/midnight-emerald.png)

## Set up the app

You need Windows 10 or 11, an internet connection, and a Gemini API key. An API key lets the app use Gemini through your Google account. You can get one from [Google AI Studio](https://aistudio.google.com/).

### If you have the Windows app

1. If you received a ZIP file, extract the whole folder.
2. Open the folder that contains `AIQuizAssistant.exe`. Keep the `_internal` folder beside it.
3. [Add your API key](#add-your-api-key) in that folder. Skip this step if your key is already set up.
4. Double-click `AIQuizAssistant.exe` and choose **Full Answer** for your first try.

You do not need to install Python for this version.

### If you have the Python source code

Install Python 3.10 or later. Open PowerShell in the folder that contains `main.py`. Run these commands once to set up the project.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

[Add your API key](#add-your-api-key) beside `main.py`. Then run this command each time you want to start the app.

```powershell
.\venv\Scripts\python.exe main.py
```

### Add your API key

1. If the folder contains `.env.example`, make a copy and name the copy `.env`. Otherwise, create a file called `.env` in Notepad. When saving, choose **All files** so the name does not end in `.txt`.
2. Open `.env` and replace the placeholder below with your own key.

   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   ```

3. Save the file. If the app is already open, quit it from the system tray and start it again.

Keep your key private. Leave `.env` out of any folder you share. If you use both versions, each looks for `.env` in its own folder.

## Try a question

In **Full Answer** mode, select the whole example below and press **Ctrl+C**.

```text
What is 15% of 240?
A. 24
B. 30
C. 36
D. 42
```

If automatic sending is off, click **Clipboard**, check the preview, and choose **Send to Gemini**.

The expected answer is **C. 36** because `240 × 0.15 = 36`. Gemini can make mistakes, so check the explanation as you practice.

### Use a screenshot

1. Click **Screenshot**. The app hides its window.
2. Drag a box around the question and all its choices. Press **Esc** to cancel.
3. Check the preview and click **Send to Gemini**. The app sends only the selected area.

### Use the controls

| What you want to do | How to do it |
| --- | --- |
| Copy text from a result | Click **Copy question** or **Copy Answer**. |
| Try a failed request again | Click **Retry**. This also works for the last failed screenshot. |
| Find a previous answer | Open **History**, search for a word, select a result, and click **Show answer**. |
| Clear the current result | Click **Clear**. Your history stays available. |
| Remove saved answers for this session | Open **History** and click **Clear history**. This also clears answers the app remembers for repeat questions. |
| Pause automatic sending | Right-click the tray icon and choose **Pause Listening**. You can still use **Clipboard** and **Screenshot**. |
| Reopen the window | Right-click the tray icon and choose **Open Window**. |
| Exit the app | Right-click the tray icon and choose **Quit**. Closing the window with **×** leaves the app running. |

The **system tray** is the area beside the Windows clock. If you cannot see the app icon, click the small arrow there to show hidden icons.

The bottom of the window shows how many answers you received, the average wait, and how many answers were **cached**. A cached answer comes from an earlier request in the same session. The average includes repeat answers and excludes failed requests.

## Settings

Click the sliders icon at the top of the window or choose **Settings** from the tray menu. Select **Save changes** when you finish.

| Section | What you can change |
| --- | --- |
| **General** | Choose a startup mode and decide whether to send copied questions automatically. |
| **AI configuration** | Choose the main Gemini model and an optional backup model. Leave the backup field empty to disable it. |
| **Appearance** | Choose Midnight Emerald or Daylight, adjust text size, and pick an accent color. |
| **Notifications** | Turn the answer pop-up on or off, choose a corner, and set how long it stays visible. |
| **Privacy** | Keep the last 10, 25, or 50 results, or turn history off. Turning it off also disables caching. |
| **About** | Check the app version. |

Settings carry over when you restart. History ends when you quit. For screenshots, history keeps the text Gemini read and its answer. A failed screenshot stays in memory for **Retry** until you submit another question, get a successful answer, or quit.

## Troubleshooting

| Problem | What to try |
| --- | --- |
| The app cannot find my key | Check that `.env` is beside the file you launched. Make sure it is not named `.env.txt`. Restart the app after editing it. |
| Nothing happens when I copy a question | Check **Pause Listening** and **Settings → General**. Copy the question and 2 to 5 choices together. Try **Clipboard** to preview it. |
| The app cannot read my choices | Put each choice on its own line and label them A, B, C, and so on. Copied questions must contain 20 to 2,500 characters. For unusual layouts, try **Screenshot**. |
| I copied several questions but only saw the last answer | Wait for each answer before copying another question. The app gives priority to the latest question. |
| I see **Server Busy**, **Network Drop**, or **Rate Limit** | Check your connection, wait a moment, and click **Retry**. If the rate limit continues, check your Gemini usage. |
| A screenshot fails | Include all choices and make sure the text is readable. Your model needs to support images and structured replies. |
| Changing the model in `.env` has no effect | Open **Settings → AI configuration**. Model names saved there take priority over `.env`. |
| I still see the old version | Quit the running app from the tray, then open the updated executable. |

For more details, open `quiz_assistant.log` beside `main.py` or `AIQuizAssistant.exe`.

## For developers

<details>
<summary>Get the code and build the Windows app</summary>

```powershell
git clone https://github.com/by-shafan/quiz-assistant.git
Set-Location quiz-assistant
```

Follow the [Python setup](#if-you-have-the-python-source-code). The app uses PySide6 for the interface and the Google Gen AI SDK for requests. You can set `GEMINI_MODEL` and `GEMINI_FALLBACK_MODEL` in `.env`.

Quit the app before rebuilding. If you have a key or logs in the existing output folder, back them up before replacing it. Run `make_icon.py` first if you changed the icon.

```powershell
.\venv\Scripts\python.exe -m pip install pyinstaller
.\venv\Scripts\python.exe -m PyInstaller --onedir --windowed --icon=icon.ico --collect-data certifi --name=AIQuizAssistant main.py
```

The output is in `dist\AIQuizAssistant`. For local use, add your own `.env` beside the executable. Rebuild after changing the Python code.

</details>

<details>
<summary>Run offline tests and live checks</summary>

The offline tests use sample replies and do not contact Gemini.

```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Each live check sends two practice questions to Gemini and uses API quota. It uses a separate test clipboard. It checks both answer modes, settings, and question cards. When history is on, it also checks search, restoring answers, and caching.

```powershell
.\venv\Scripts\python.exe main.py --check-live
$LASTEXITCODE
(Start-Process -FilePath .\dist\AIQuizAssistant\AIQuizAssistant.exe -ArgumentList '--check-live' -WindowStyle Hidden -Wait -PassThru).ExitCode
```

An exit code of `0` means the check passed. See each version's log for details. These checks skip physical screen selection and native Windows effects.

</details>

<details>
<summary>Measure answer accuracy and response time</summary>

These commands send practice questions and sample images to Gemini. They use API quota. The answer key stays on your computer.

```powershell
.\venv\Scripts\python.exe benchmark.py --live --output rerun.json
.\venv\Scripts\python.exe benchmark.py --live --holdout --output rerun-holdout.json
```

The first six questions adapt IndiaBIX exercises on [trains](https://www.indiabix.com/aptitude/problems-on-trains/) and [time and work](https://www.indiabix.com/aptitude/time-and-work/). The remaining questions are original.

| Saved run | Correct letters | Median wait | Longest wait |
| --- | ---: | ---: | ---: |
| [First text run](benchmark-results.json) | 10/12 | 4.64 s | 5.53 s |
| [Updated text and image run](benchmark-updated.json) | 16/16 | 1.66 s | 4.00 s |
| [New questions](benchmark-holdout.json) | 8/8 | 2.76 s | 4.50 s |

The first run excluded four images because a missing font made them unreadable. The two later runs used 20 different questions. Four appeared again as images. Scores cover the selected letters only. Timing covers successful requests from submission to reply and excludes manual screen selection, preview, and display time. Results can vary.

</details>
