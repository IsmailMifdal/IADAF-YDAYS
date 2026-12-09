"""Two defects of the served model, caught on its output.

* **Instruction echo.** v5B sometimes opens with a line that only restates
  an instruction — « أجب بالفرنسية: » (« answer in French: »), « Answer in
  English: » — and once answered with nothing else. Such a first line is
  dropped.
* **Repetition loop.** A long list can run away (« une attestation de
  bourses de mobilité … » for 19 s). Sampling penalties do not cure it:
  measured on TRT-LLM, ``frequency_penalty`` 0.3 *caused* loops and
  ``repetition_penalty`` 1.1 cut answers to 40-70 tokens. The answer is
  stopped instead when the same word sequence keeps coming back.
"""

from __future__ import annotations

import re
from typing import Optional

# A line that only says which language to answer in, or how to answer.
_ECHO = re.compile(
    r"^\s*[\*#>\-\s]*("
    r"أجب|الإجابة\s+ب|"
    r"answer\s+in|reply\s+in|respond\s+in|"
    r"r[ée]ponds?\s+(en|uniquement|toujours)|r[ée]ponse\s+en|"
    r"responde\s+(en|[íi]ntegramente|solo)|respuesta\s+en"
    r")[^\n]{0,80}$",
    re.I,
)
_ECHO_MAX_CHARS = 100
# How an echo line starts: a stream is held back only while its first line
# could still be one, so a normal answer is not delayed.
_ECHO_STARTS = (
    "أجب", "الإجابة ب", "answer in", "reply in", "respond in",
    "réponds", "reponds", "réponse en", "reponse en", "responde", "respuesta en",
)


def _could_be_echo(head: str) -> bool:
    head = head.lstrip(" *#>-\n").lower()
    return not head or any(s.startswith(head) or head.startswith(s) for s in _ECHO_STARTS)

_WORD = re.compile(r"\w+", re.UNICODE)


def is_instruction_echo(line: str) -> bool:
    """True for a first line that only restates an instruction."""
    line = line.strip()
    return bool(line) and len(line) <= _ECHO_MAX_CHARS and _ECHO.match(line) is not None


def strip_instruction_echo(text: str) -> str:
    """*text* without a leading instruction-echo line."""
    head, sep, rest = text.lstrip().partition("\n")
    return rest.lstrip("\n") if is_instruction_echo(head) else text


class LoopDetector:
    """Says when the text fed so far has started to loop.

    A loop is the same run of ``ngram`` words seen ``repeats`` times. Lists
    in a real answer repeat a few words (« de moins de 3 mois » on every
    line, often with the same tail) but a twelve-word run — which spans the
    item names — only when the text loops.
    """

    def __init__(self, ngram: int = 12, repeats: int = 4) -> None:
        self.ngram = ngram
        self.repeats = repeats
        self._words: list[str] = []
        self._counts: dict[tuple[str, ...], int] = {}
        self._pending = ""

    def feed(self, piece: str) -> bool:
        """Add *piece*; True once the text loops."""
        text = self._pending + piece
        # The last word may be cut mid-way: keep it for the next piece.
        words = _WORD.findall(text.lower())
        if text and text[-1].isalnum() and words:
            self._pending = words.pop()
        else:
            self._pending = ""
        for word in words:
            self._words.append(word)
            if len(self._words) >= self.ngram:
                gram = tuple(self._words[-self.ngram:])
                self._counts[gram] = self._counts.get(gram, 0) + 1
                if self._counts[gram] >= self.repeats:
                    return True
        return False


def truncate_loop(text: str, ngram: int = 12, repeats: int = 4) -> str:
    """*text* cut where it starts looping (whole answers, non-streamed)."""
    detector = LoopDetector(ngram, repeats)
    for chunk in re.finditer(r"\S+\s*", text):
        if detector.feed(chunk.group()):
            return text[: chunk.start()].rstrip()
    return text


class StreamGuard:
    """Applies both guards to a stream of pieces.

    The first line is held back until it is complete (or clearly too long
    to be an echo), then released unless it is an echo. ``stopped`` turns
    True when the stream loops: the caller stops reading.
    """

    def __init__(self) -> None:
        self._head: Optional[str] = ""
        self._loop = LoopDetector()
        self.stopped = False
        self.emitted = 0

    def push(self, piece: str) -> str:
        """Text to send for *piece* (possibly empty)."""
        if self.stopped:
            return ""
        if self._head is not None:
            self._head += piece
            first, sep, rest = self._head.lstrip().partition("\n")
            if not sep and len(first) <= _ECHO_MAX_CHARS and _could_be_echo(first):
                return ""  # first line could still be an echo: wait for its end
            held, self._head = self._head, None
            piece = (rest.lstrip("\n") if sep else "") if is_instruction_echo(first) else held
        if self._loop.feed(piece):
            self.stopped = True
            return ""
        self.emitted += len(piece.strip())
        return piece

    def flush(self) -> str:
        """What is still held back, at the end of the stream."""
        if self._head is None:
            return ""
        held, self._head = self._head, None
        if is_instruction_echo(held):
            return ""
        self.emitted += len(held.strip())
        return held
