"""Machine-readable zone (ICAO Doc 9303) of passports, ID cards, residence permits.

Only what the rules need is returned — the kind of document, whether its
check digits hold, and its expiry date. Names, document number, nationality
and birth date are read to verify the check digits, then dropped
(data minimisation, RGPD art. 5.1.c).
"""

import re
from dataclasses import dataclass
from datetime import date
from typing import Optional



@dataclass(frozen=True)
class MrzResult:
    format: str  # "TD1" (ID card, residence permit), "TD2", "TD3" (passport)
    document_code: str  # first letters, e.g. "P", "ID", "IR"
    checks_valid: bool
    expiry: Optional[date]


def check_digit(field: str) -> int:
    """ICAO 9303 check digit: weights 7-3-1, letters A=10…Z=35, filler '<'=0."""
    total = 0
    for i, char in enumerate(field):
        if char.isdigit():
            value = int(char)
        elif "A" <= char <= "Z":
            value = ord(char) - ord("A") + 10
        else:  # '<'
            value = 0
        total += value * (7, 3, 1)[i % 3]
    return total % 10


def _valid(field: str, digit: str) -> bool:
    return digit.isdigit() and check_digit(field) == int(digit)


def _expiry(yymmdd: str) -> Optional[date]:
    if not yymmdd.isdigit():
        return None
    yy, mm, dd = int(yymmdd[:2]), int(yymmdd[2:4]), int(yymmdd[4:])
    # Expiry dates are close to today: a two-digit year far in the future
    # belongs to the previous century.
    year = 2000 + yy if 2000 + yy <= date.today().year + 50 else 1900 + yy
    try:
        return date(year, mm, dd)
    except ValueError:
        return None


_LINE_CHARS = re.compile(r"[^A-Z0-9<]")
# What OCR reads in place of a digit, in fields that can only hold digits
# (dates, check digits). Never applied to names or document numbers.
_AS_DIGIT = str.maketrans({"O": "0", "Q": "0", "D": "0", "U": "0", "I": "1", "L": "1",
                           "Z": "2", "S": "5", "G": "6", "B": "8", "<": "0"})
_WIDTHS = (30, 36, 44)


def _clean(raw: str) -> str:
    """A text line as MRZ characters: upper case, no spaces, « read as <."""
    line = raw.upper().replace("«", "<").replace(" ", "")
    return _LINE_CHARS.sub("", line)


def _candidate_lines(text: str) -> list[str]:
    lines = []
    for raw in text.splitlines():
        line = _clean(raw)
        # One character more or less than a real width: OCR adds a stray
        # mark or drops a filler; _fits() repairs it.
        if "<" in line and any(abs(len(line) - width) <= 1 for width in _WIDTHS):
            lines.append(line)
    return lines


def _fits(line: str, width: int) -> list[str]:
    """``line`` brought to ``width``: as is, one character dropped, or one filler added."""
    if len(line) == width:
        return [line]
    if len(line) == width + 1:
        return list(dict.fromkeys(line[:i] + line[i + 1:] for i in range(len(line))))
    if len(line) == width - 1:
        return [line + "<"]
    return []


def _digits(line: str, *spans: tuple) -> str:
    """``line`` with OCR look-alikes turned into digits inside ``spans``."""
    chars = list(line)
    for start, end in spans:
        for i in range(start, min(end, len(chars))):
            chars[i] = chars[i].translate(_AS_DIGIT)
    return "".join(chars)


def _read_td1(l1: str, l2: str) -> MrzResult:
    l1 = _digits(l1, (14, 15))
    l2 = _digits(l2, (0, 7), (8, 15), (29, 30))
    composite = l1[5:30] + l2[0:7] + l2[8:15] + l2[18:29]
    valid = (_valid(l1[5:14], l1[14]) and _valid(l2[0:6], l2[6])
             and _valid(l2[8:14], l2[14]) and _valid(composite, l2[29]))
    return MrzResult("TD1", l1[0:2].rstrip("<"), valid, _expiry(l2[8:14]))


def _read_two_lines(l1: str, l2: str) -> MrzResult:
    """TD2 (36) and TD3 (44); visas (MRV-B, MRV-A) share their layout but
    carry no composite check digit."""
    width = len(l1)
    code = l1[0:2].rstrip("<")
    is_visa = code.startswith("V")
    last = width - 1
    l2 = _digits(l2, (9, 10), (13, 20), (21, 28), (last, width))
    valid = _valid(l2[0:9], l2[9]) and _valid(l2[13:19], l2[19]) and _valid(l2[21:27], l2[27])
    if width == 44 and not is_visa:
        l2 = _digits(l2, (42, 43))
        valid = valid and _valid(l2[28:42], l2[42]) and _valid(l2[0:10] + l2[13:20] + l2[21:43], l2[43])
    elif width == 36 and not is_visa:
        valid = valid and _valid(l2[0:10] + l2[13:20] + l2[21:35], l2[35])
    fmt = ("MRV-A" if width == 44 else "MRV-B") if is_visa else ("TD3" if width == 44 else "TD2")
    return MrzResult(fmt, code, valid, _expiry(l2[21:27]))


def parse(text: str) -> Optional[MrzResult]:
    """Find and parse an MRZ in ``text`` (OCR or PDF text), or return None.

    OCR often misreads one character of an MRZ. Every repair of the lines
    is tried, and the reading whose check digits hold is kept; when none
    does, the first one is returned, marked invalid.
    """
    lines = _candidate_lines(text)
    fallback: Optional[MrzResult] = None

    for i in range(len(lines)):
        # TD1: three lines of 30.
        if i + 2 < len(lines):
            for l1 in _fits(lines[i], 30):
                for l2 in _fits(lines[i + 1], 30):
                    if not _fits(lines[i + 2], 30):
                        continue
                    result = _read_td1(l1, l2)
                    if result.checks_valid:
                        return result
                    fallback = fallback or result

        if i + 1 < len(lines):
            for width in (36, 44):
                for l1 in _fits(lines[i], width):
                    for l2 in _fits(lines[i + 1], width):
                        result = _read_two_lines(l1, l2)
                        if result.checks_valid:
                            return result
                        fallback = fallback or result

    return fallback
