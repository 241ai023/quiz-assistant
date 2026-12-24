import re
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication

OPTION_LABELS = ("A", "B", "C", "D", "E")

# Multi-line explicit option prefixes: A., B), (C), D:, E., 1.-5., or -, *, •
_LETTER_OPTION_RE = re.compile(r"^\s*(?:\(?([A-Ea-e])[\.\)\:]|\(([A-Ea-e])\))\s+(.+)$")
_NUMBER_OPTION_RE = re.compile(r"^\s*(?:\(?([1-5])[\.\)\:]|\(([1-5])\))\s+(.+)$")
_BULLET_OPTION_RE = re.compile(r"^\s*[\-\*\•]\s+(.+)$")

# Inline labeled options on a single line, e.g. "Question? A. opt1 B. opt2 ..."
_INLINE_OPTION_RE = re.compile(r"(?:^|\s)\(?([A-Ea-e])[\.\)]\s+\S")

_QUIZ_STARTER_RE = re.compile(
    r"^(?:what|which|who|whom|whose|where|when|why|how|select|choose|identify|"
    r"pick|find|determine|calculate|compute|evaluate|name)\b",
    re.IGNORECASE,
)


def option_labels(text: str) -> list[str]:
    matches = [_LETTER_OPTION_RE.match(line) for line in text.splitlines()]
    labels = [(m[1] or m[2]).upper() for m in matches if m]
    if len(labels) >= 2:
        return labels
    return [m[1].upper() for m in _INLINE_OPTION_RE.finditer(text)]


def _format_choices(lines, matches):
    parts = lines[:matches[0][1]]
    for idx, (match, start) in enumerate(matches):
        end = matches[idx + 1][1] if idx + 1 < len(matches) else len(lines)
        parts.append(f"{OPTION_LABELS[idx]}. {match[match.lastindex].strip()}")
        parts.extend(lines[start + 1:end])
    return "\n".join(parts)


class ClipboardWatcher(QObject):
    """Listens to the system clipboard and emits cleaned MCQ questions."""

    question_detected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.clipboard = QApplication.clipboard()
        self.is_paused = False

        # Remember whatever is already in the clipboard on startup
        self._last_text = self._clean_text(self.clipboard.text())

        # Short debounce timer so browsers/PDFs finish releasing the clipboard lock
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(50)
        self._debounce_timer.timeout.connect(self._process_clipboard)

        # Connect directly to Windows' clipboard change event
        self.clipboard.dataChanged.connect(self._on_clipboard_changed)

    def set_paused(self, paused: bool):
        """Pauses or resumes clipboard monitoring from the tray menu."""
        self.is_paused = paused
        if paused:
            self._debounce_timer.stop()

    def ignore_text(self, text: str):
        """Marks text as already seen so copying an answer from the app doesn't re-trigger AI."""
        self._last_text = self._clean_text(text)

    def _clean_text(self, text: str) -> str:
        """Removes messy extra spaces and blank lines from copied web text."""
        if not text:
            return ""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)

    def _has_inline_options(self, text: str) -> bool:
        """Detects single-line or inline MCQs like 'Question? A. foo B. bar ...'."""
        matches = [m.group(1).upper() for m in _INLINE_OPTION_RE.finditer(text)]
        if len(matches) < 2:
            return False
        # Require sequential option letters starting from A (e.g., A, B or A..E)
        expected = list(OPTION_LABELS[: len(matches)])
        if matches != expected:
            return False
        first_match = _INLINE_OPTION_RE.search(text)
        return first_match is not None and first_match.start() >= 8

    def _is_valid_unlabeled_options(self, option_lines: list[str]) -> bool:
        """Checks that unlabeled lines look like concise MCQ choices, not prose paragraphs."""
        if not (2 <= len(option_lines) <= 5):
            return False
        for line in option_lines:
            if len(line) > 160 or ". " in line or line.endswith("?"):
                return False
        return True

    def _prepare_mcq(self, text: str) -> str | None:
        """
        Validates that `text` is an MCQ with answer options and normalizes
        unlabeled (or numbered/bulleted) options to A..E in order.
        Returns None for standalone questions without options or non-MCQ text.
        """
        if len(text) < 20 or len(text) > 2500:
            return None
        if text.lower().startswith(("http://", "https://", "www.")) and "\n" not in text:
            return None

        lines = text.splitlines()
        # Some practice sheets number both the question and the choices.
        if re.match(r"^\d+[.)]\s+", lines[0]) and "?" in lines[0]:
            lines[0] = re.sub(r"^\d+[.)]\s+", "", lines[0], count=1)
            text = "\n".join(lines)

        # 1. Multi-line explicit A-E lettered options (require question stem before options)
        letter_indices = [i for i, line in enumerate(lines) if _LETTER_OPTION_RE.match(line)]
        if len(letter_indices) >= 2:
            labels = option_labels(text)
            if letter_indices[0] and labels == list(OPTION_LABELS[:len(labels)]):
                return text
            return None

        for pattern in (_NUMBER_OPTION_RE, _BULLET_OPTION_RE):
            matches = [(m, i) for i, line in enumerate(lines) if (m := pattern.match(line))]
            if len(matches) < 2:
                continue
            if len(matches) > 5 or not matches[0][1]:
                return None
            if pattern is _NUMBER_OPTION_RE:
                if any(int(m[1] or m[2]) != i for i, (m, _) in enumerate(matches, 1)):
                    return None
                if any(re.match(r"^\(?\d+[.):]\s", line) for line in lines[matches[0][1]:]
                       if not pattern.match(line)):
                    return None
            return _format_choices(lines, matches)

        # 3. Single-line / inline labeled MCQs (e.g., "Question? A. One B. Two ...")
        if self._has_inline_options(text):
            return text
        if len(list(_INLINE_OPTION_RE.finditer(text))) >= 2:
            return None

        # 4. Unlabeled multi-line MCQs -> assign A..E in order
        if len(lines) >= 3:
            # 4a. Stem explicitly ends with ?, :, or contains fill-in-the-blank ___
            split_idx = None
            for i in range(len(lines) - 2):
                line = lines[i]
                if line.endswith(("?", ":")) or "___" in line:
                    split_idx = i + 1
                    break

            if split_idx is not None:
                candidate_options = lines[split_idx:]
                if self._is_valid_unlabeled_options(candidate_options):
                    stem = "\n".join(lines[:split_idx])
                    labeled = [
                        f"{OPTION_LABELS[idx]}. {opt}"
                        for idx, opt in enumerate(candidate_options)
                    ]
                    return f"{stem}\n" + "\n".join(labeled)

            # 4b. Question/quiz-verb stem (or incomplete sentence stem + 4-5 concise options)
            is_prompt_stem = bool(_QUIZ_STARTER_RE.match(lines[0])) or (
                4 <= len(lines[1:]) <= 5
                and len(lines[0].split()) >= 3
                and not lines[0].endswith((".", ";", "{", "}"))
                and all(len(opt) <= 80 for opt in lines[1:])
            )
            if is_prompt_stem and self._is_valid_unlabeled_options(lines[1:]):
                labeled = [
                    f"{OPTION_LABELS[idx]}. {opt}"
                    for idx, opt in enumerate(lines[1:])
                ]
                return f"{lines[0]}\n" + "\n".join(labeled)

        return None

    def _looks_like_quiz_question(self, text: str) -> bool:
        """Returns True only when copied text is an MCQ containing answer options."""
        return self._prepare_mcq(text) is not None

    def allow_retry(self):
        self._last_text = ""

    def read_question(self):
        return self._prepare_mcq(self._clean_text(self.clipboard.text()))

    def _on_clipboard_changed(self):
        """Schedules a debounced read whenever the user presses Ctrl+C."""
        if self.is_paused:
            return
        self._debounce_timer.start()

    def _process_clipboard(self):
        """Reads and evaluates the clipboard after the brief lock window passes."""
        if self.is_paused:
            return

        raw_text = self.clipboard.text()
        cleaned_text = self._clean_text(raw_text)

        if not cleaned_text or cleaned_text == self._last_text:
            return

        self._last_text = cleaned_text

        formatted_mcq = self._prepare_mcq(cleaned_text)
        if not formatted_mcq:
            return
        # Loose matches are available via the explicit clipboard preview only.
        first_choice = next((i for i, line in enumerate(formatted_mcq.splitlines())
                             if _LETTER_OPTION_RE.match(line)), None)
        if first_choice is not None:
            stem = "\n".join(formatted_mcq.splitlines()[:first_choice])
        else:
            inline = _INLINE_OPTION_RE.search(formatted_mcq)
            stem = formatted_mcq[:inline.start()] if inline else ""
        if not ("?" in stem or "___" in stem or _QUIZ_STARTER_RE.match(stem)):
            return
        if re.search(r"(?i)\b(password|passcode|secret|api[_ -]?key|token)\s*[:=]|\S+@\S+\.\S+", cleaned_text):
            return
        self.question_detected.emit(formatted_mcq)
