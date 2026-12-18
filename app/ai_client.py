import os
import re
import sys
import threading
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from PySide6.QtCore import QThread, Signal


def get_base_dir() -> Path:
    """Returns the .exe folder when packaged, or the project root during development."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


# Always load .env from the app's own folder
load_dotenv(dotenv_path=get_base_dir() / ".env", override=True)

FULL_ANSWER_INSTRUCTION = """You are an accurate, concise quiz assistant.
Analyze the user's multiple-choice question and its answer options (labeled A through E, or assigned A, B, C, D, E in order if unlabeled).
Respond in this exact format:
Correct Answer: <Option Letter and Text>

Explanation:
<2-4 clear, concise sentences explaining why this answer is correct>"""

OPTION_ONLY_INSTRUCTION = """You are an accurate quiz assistant.
Analyze the user's multiple-choice question and its answer options.
If the options do not have explicit labels, assign them in order as A (first), B (second), C (third), D (fourth), and E (fifth).
Return ONLY the single correct option letter (A, B, C, D, or E) with no punctuation, no extra words, and no explanation."""


def _friendly_error(exc: Exception) -> tuple[str, str]:
    """Maps raw API/network exceptions to (short_badge_text, detailed_message)."""
    msg = str(exc).lower()

    if any(
        word in msg
        for word in (
            "getaddrinfo",
            "connection",
            "network",
            "timeout",
            "timed out",
            "dns",
            "disconnected",
            "remoteprotocolerror",
            "reset",
        )
    ):
        return (
            "Network Drop",
            "Connection to Gemini was interrupted. Check your internet/VPN and copy the question again.",
        )
    if (
        "503" in msg
        or "504" in msg
        or "unavailable" in msg
        or "high demand" in msg
        or "overloaded" in msg
        or "deadline" in msg
    ):
        return (
            "Server Busy",
            "Gemini is temporarily experiencing high demand. Try copying the question again in a moment.",
        )
    if "429" in msg or "quota" in msg or "resource_exhausted" in msg:
        return (
            "Rate Limit",
            "API rate limit reached. Wait a few seconds before copying the next question.",
        )
    if "401" in msg or "403" in msg or "api key" in msg or "permission" in msg:
        return (
            "Key Error",
            "Your GEMINI_API_KEY was rejected. Check your .env file and verify the key is active.",
        )

    return ("API Error", f"Unexpected error: {exc}")


class GeminiClient:
    """Handles communication with the Gemini API with caching and fallback support."""

    def __init__(self, model: str | None = None, fallback_model: str | None = None):
        api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
        if not api_key or api_key == "your_actual_api_key_here":
            raise ValueError(
                f"GEMINI_API_KEY not found.\nMake sure your .env file is inside:\n{get_base_dir()}"
            )
        self._api_key = api_key
        self._client_lock = threading.Lock()
        self.client = self._create_client()
        self.model = (
            model or os.getenv("GEMINI_MODEL") or "gemini-4-hydrogen"
        ).strip() or "gemini-4-hydrogen"
        self.fallback_model = (
            fallback_model
            if fallback_model is not None
            else (os.getenv("GEMINI_FALLBACK_MODEL") or "gemini-3.8-flash")
        ).strip()
        self._cache: dict[tuple[str, str], str] = {}

    def _create_client(self):
        return genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(timeout=15000),  # 15-second hard timeout
        )

    def _normalize_option(self, text: str) -> str:
        """Cleans responses like 'B.' or 'Option E' down to just 'B' or 'E'."""
        cleaned = text.strip().strip("*").strip()
        match = re.fullmatch(r"(?:option\s+)?([A-Ea-e])[\.\)\:]?", cleaned, re.IGNORECASE)
        if match:
            return match.group(1).upper()
        return cleaned

    def _call_model(self, model_name: str, question_text: str, instruction: str) -> str:
        """Calls a specific Gemini model with 1 automatic retry on transient socket drops."""
        for attempt in range(2):
            try:
                response = self.client.models.generate_content(
                    model=model_name,
                    contents=question_text,
                    config=types.GenerateContentConfig(
                        system_instruction=instruction,
                        temperature=0.1,
                    ),
                )
                return (response.text or "").strip()
            except Exception as exc:
                err_text = str(exc).lower()
                is_transient = any(
                    word in err_text
                    for word in (
                        "disconnected",
                        "remoteprotocolerror",
                        "timeout",
                        "timed out",
                        "connection",
                        "reset",
                    )
                )
                if attempt == 0 and is_transient:
                    with self._client_lock:
                        self.client = self._create_client()
                    time.sleep(0.5)
                    continue
                raise
        return ""

    def get_answer(self, question_text: str, mode: str) -> str:
        """Returns a cached answer if available, otherwise queries primary then fallback model."""
        cache_key = (question_text, mode)
        if cache_key in self._cache:
            return self._cache[cache_key]

        instruction = (
            OPTION_ONLY_INSTRUCTION if mode == "option_only" else FULL_ANSWER_INSTRUCTION
        )

        try:
            answer = self._call_model(self.model, question_text, instruction)
        except Exception as exc:
            err_text = str(exc).lower()
            is_busy = any(
                word in err_text
                for word in (
                    "503",
                    "504",
                    "429",
                    "unavailable",
                    "high demand",
                    "overloaded",
                    "deadline",
                    "quota",
                    "resource_exhausted",
                    "disconnected",
                    "timeout",
                    "timed out",
                )
            )
            if is_busy and self.fallback_model and self.fallback_model != self.model:
                answer = self._call_model(self.fallback_model, question_text, instruction)
            else:
                raise

        if mode == "option_only" and answer:
            answer = self._normalize_option(answer)

        if answer:
            self._cache[cache_key] = answer
        return answer


class AIWorker(QThread):
    """Runs a Gemini API call in the background so the UI never freezes."""

    answer_ready = Signal(int, str, str, str)  # (request_id, question, answer, mode)
    error_occurred = Signal(int, str, str)     # (request_id, short_error, detailed_error)

    def __init__(self, request_id: int, gemini_client: GeminiClient, question: str, mode: str):
        super().__init__()
        self.request_id = request_id
        self.gemini_client = gemini_client
        self.question = question
        self.mode = mode

    def run(self):
        try:
            answer = self.gemini_client.get_answer(self.question, self.mode)
            if not answer:
                self.error_occurred.emit(
                    self.request_id,
                    "Empty Reply",
                    "Gemini returned an empty response. Try copying the question again.",
                )
            else:
                self.answer_ready.emit(self.request_id, self.question, answer, self.mode)
        except Exception as e:
            short_msg, detailed_msg = _friendly_error(e)
            self.error_occurred.emit(self.request_id, short_msg, detailed_msg)