"""Run with --live to send fixed practice questions to the configured Gemini API."""
import argparse
import json
import os
from pathlib import Path
from time import perf_counter
from statistics import median

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QBuffer, QEventLoop, QIODevice, QSettings, QTimer
from PySide6.QtGui import QImage, QPainter, QFont, QFontDatabase, QFontMetrics
from PySide6.QtWidgets import QApplication
from app.ai_client import GeminiClient, RequestManager
from app.clipboard import ClipboardWatcher

# Adapted from https://www.indiabix.com/aptitude/problems-on-trains/ (1-3)
# and https://www.indiabix.com/aptitude/time-and-work/ (1-3), then original items.
CASES = [
    ("pole", "At 60 km/h a train passes a post in 9 seconds. How long is it in metres?", "120|180|324|150", "D"),
    ("runner", "A 125 m train overtakes a runner going 5 km/h in 10 s. What is its speed in km/h?", "45|50|54|55", "B"),
    ("bridge", "At 45 km/h a 130 m train clears a bridge in 30 s. How long is the bridge in metres?", "200|225|245|250", "C"),
    ("fraction", "Two workers need 15 and 20 days alone. What fraction remains after 4 days together?", "1/4|1/10|7/15|8/15", "D"),
    ("third", "A and B take 16 and 12 days alone. Together with C they take 4. How many days does C need alone?", "9.2|9.4|9.6|10", "C"),
    ("cycle", "A, B and C need 20, 30 and 60 days alone. A works daily, B and C join every third day. How many days in total?", "12|15|16|18", "B"),
    ("discount", "A price rises 25% then falls 20%. What is the net change?", "0%|5% increase|5% decrease|10% decrease", "A"),
    ("draw", "A bag has 4 red and 6 blue balls. What is the chance of two reds without replacement?", "4/25|1/5|2/15|1/3", "C"),
    ("logic", "All poets read. No reader is asleep. Which follows?", "No poet is asleep|All readers are poets|Some poets sleep|Everyone reads", "A"),
    ("order", "P is before Q, R is after Q and S is before P. Who is third from the start?", "S|P|R|Q", "D"),
    ("verbal", "Which word is closest in meaning to concise?", "verbose|brief|ambiguous|repetitive", "B"),
    ("average", "Five scores average 68. Replacing 42 with 77 gives what new average?", "71|73|75|77", "C"),
]


HOLDOUT = [
    ("mixture", "A 40 L tank contains 30% acid. How many litres must be removed and replaced with water to get 21% acid?", "9|10|12|14", "C"),
    ("arrangements", "How many distinct arrangements of LETTER have both Es together?", "60|90|120|180", "A"),
    ("bayes", "One fair coin and one double-headed coin are equally likely to be picked. Given two heads in two flips, what is the probability the picked coin is fair?", "1/2|1/3|1/4|1/5", "D"),
    ("clock", "What is the smaller angle in degrees between the hands at 4:40?", "90|100|110|120", "B"),
    ("pipes", "A pipe fills a tank in 6 h and a drain empties it in 9 h. Starting empty, both run for 3 h, then the drain closes. How many hours from the start until full?", "5|6|7|8", "D"),
    ("committee", "How many ways can a team of 3 be chosen from 5 engineers and 4 artists with at least 2 engineers?", "50|40|60|70", "A"),
    ("weighted", "A class of 20 averages 72, and another of 30 averages 82. What is the combined mean?", "75|77|78|80", "C"),
    ("deduction", "Some writers are pilots. All pilots are swimmers. Which must follow?", "All writers swim|Some swimmers are writers|No writers swim|All swimmers fly", "B"),
]


def render(text):
    font = QFont("Arial", 13)
    metrics = QFontMetrics(font)
    if not all(metrics.inFont(c) for c in text if not c.isspace()):
        raise RuntimeError("Missing glyphs in the practice image font")
    width = max(metrics.horizontalAdvance(line) for line in text.splitlines())
    image = QImage(width + 50, 260, QImage.Format.Format_RGB32)
    image.fill(0xffffff)
    painter = QPainter(image)
    painter.setFont(font)
    for i, line in enumerate(text.splitlines()):
        painter.drawText(20, 35 + i * 40, line)
    painter.end()
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buf, "PNG")
    return bytes(buf.data())


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", required=True, action="store_true")
    parser.add_argument("--holdout", action="store_true")
    parser.add_argument("--output", default="rerun.json")
    args = parser.parse_args()
    app = QApplication([])
    if os.name == "nt":
        QFontDatabase.addApplicationFont(os.path.join(os.environ["WINDIR"], "Fonts", "arial.ttf"))
    render("Check font availability 123")
    watcher = ClipboardWatcher()
    client = GeminiClient()
    settings = QSettings("AIQuizAssistant", "Preferences")
    client.model = settings.value("model", client.model)
    client.fallback_model = settings.value("fallback", client.fallback_model)
    manager = RequestManager(client)
    loop = QEventLoop()
    rows = []

    def complete(answer="", error=""):
        row.update(answer=answer, error=error, seconds=round(perf_counter()-start, 3))
        loop.quit()

    def detected(text):
        guard.stop()
        manager.submit(text, mode)

    guard = QTimer()
    guard.setSingleShot(True)
    guard.timeout.connect(lambda: complete(error="missed input"))
    watcher.question_detected.connect(detected)
    manager.answered.connect(lambda q, a, m: complete(a.removeprefix("Correct Answer: ")[0]))
    manager.failed.connect(lambda short, detail: complete(error=short))
    cases = HOLDOUT if args.holdout else CASES + CASES[:4]
    for i, (name, stem, choices, key) in enumerate(cases):
        image = i >= (6 if args.holdout else len(CASES))
        mode = "full" if i % 2 else "option_only"
        labels = "1234" if i % 3 == 1 else "ABCD"
        text = stem + "".join(f"\n{k}. {v}" for k, v in zip(labels, choices.split("|")))
        source = render(text) if image else text
        row = dict(case=name, image=image, mode=mode, expected=key)
        start = perf_counter()
        if image:
            manager.submit(source, mode)
        else:
            guard.start(1000)
            app.clipboard().setText(source)
        loop.exec()
        rows.append(row)
        print(row, flush=True)
        Path(args.output).write_text(json.dumps(dict(model=client.model, fallback=client.fallback_model,
                                                     results=rows), indent=2), encoding="utf-8")
        if len(rows) >= 3 and all(r["error"] in ("Key Error", "Rate Limit", "Network Drop", "API Error")
                                  for r in rows[-3:]):
            break
    manager.shutdown()
    times = [r["seconds"] for r in rows if r["answer"]]
    print("correct", sum(r["answer"] == r["expected"] for r in rows), "answered", len(times),
          "attempted", len(rows), "median", median(times) if times else None)


if __name__ == "__main__":
    run()
