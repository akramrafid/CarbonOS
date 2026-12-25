"""
Bengali and English bill text: digits, numbers and dates. Pure functions shared by the bill extraction engine
and the bills module.
"""
import datetime as dt
import re
import unicodedata
from decimal import Decimal

BENGALI_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_MONTHS = {
    1: ("জানুয়ারি", "জানুয়ারী", "january", "jan"), 2: ("ফেব্রুয়ারি", "ফেব্রুয়ারী", "february", "feb"),
    3: ("মার্চ", "march", "mar"), 4: ("এপ্রিল", "april", "apr"), 5: ("মে", "may"), 6: ("জুন", "june", "jun"),
    7: ("জুলাই", "july", "jul"), 8: ("আগস্ট", "আগষ্ট", "august", "aug"), 9: ("সেপ্টেম্বর", "september", "sep", "sept"),
    10: ("অক্টোবর", "october", "oct"), 11: ("নভেম্বর", "november", "nov"), 12: ("ডিসেম্বর", "december", "dec"),
}
# NFC on both sides: য় may arrive precomposed (U+09DF) or as য + nukta.
MONTHS = {unicodedata.normalize("NFC", name): num for num, names in _MONTHS.items() for name in names}


MAX_NUMBER_CHARS = 30


class BillParseError(ValueError):
    pass


def to_ascii_digits(text: str) -> str:
    return unicodedata.normalize("NFC", text).translate(BENGALI_DIGITS)


def normalise_token(text: str) -> str:
    """Matching form of a word: NFC, ASCII digits, case-folded, outer punctuation removed."""
    return to_ascii_digits(text).casefold().strip(" :;,.=()[]|/-–—")


class AmbiguousNumber(BillParseError):
    """Digits with separators that can be read in more than one way. Never guessed: a person reads the document."""


# 1234.5 · 1,234,567.5 (thousands) · 12,34,567.5 (lakh, crore: groups of two before the last three).
_NUMBER = re.compile(r"-?(\d+|\d{1,3}(,\d{3})+|\d{1,2}(,\d{2})*,\d{3})(\.\d+)?")


def parse_number(text: str) -> Decimal:
    """'১,২৩,৪৫৬.৫' or '123,456.5' → Decimal('123456.5'). Indian digit grouping is accepted. A comma anywhere else
    ('12,40', '1.234,56') could be a decimal comma, a misread dot or a lost digit, so it is refused, not removed."""
    if re.search("[০-৯]", text) and re.search("[0-9]", text):
        raise AmbiguousNumber(f"{text[:40]!r} mixes Bangla and Latin digits: no bill prints a number like that")
    s = re.sub(r"(?<=\d)[ \u00a0](?=\d)", ",", to_ascii_digits(text).strip())
    if not _NUMBER.fullmatch(s):
        if re.fullmatch(r"-?\d[\d.,]*\d", s):
            raise AmbiguousNumber(f"The separators of {text[:40]!r} can be read in more than one way")
        raise BillParseError(f"Not a number: {text!r}")
    s = s.replace(",", "")
    if len(s) > MAX_NUMBER_CHARS:  # no bill prints such a number; it would only strain the arithmetic downstream
        raise BillParseError(f"Too many digits: {text[:40]!r}")
    return Decimal(s)


_DATE_IN_NUMBERS = re.compile(r"(?<!\d)(\d{1,2})[-/.](\d{1,2})[-/.]\d{4}(?!\d)")


def day_first_unproven(texts) -> bool:
    """True when dates are written in numbers only and none of them shows which number is the day (03/04/2026). They are
    read day first, as in Bangladesh, but the document itself does not prove it."""
    pairs = [(int(a), int(b)) for t in texts for a, b in _DATE_IN_NUMBERS.findall(to_ascii_digits(t or ""))]
    return any(a != b for a, b in pairs) and all(a <= 12 and b <= 12 for a, b in pairs)


def parse_date(text: str) -> dt.date:
    """'১৫ জুলাই ২০২৫', '15 July 2025', '15-JUL-2025', '15-07-2025' or '15/07/2025' (day first) → date."""
    s = to_ascii_digits(text).strip()
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    if m:
        return _date(int(m.group(1)), int(m.group(2)), int(m.group(3)), text)
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s)
    if m:
        return _date(int(m.group(3)), int(m.group(2)), int(m.group(1)), text)
    m = re.fullmatch(r"(\d{1,2})[\s-]+([^\d\s,-]+),?[\s-]+(\d{4})", s)
    if m and m.group(2).lower() in MONTHS:
        return _date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)), text)
    raise BillParseError(f"Unrecognised date: {text!r}")


def _date(year: int, month: int, day: int, text: str) -> dt.date:
    try:
        return dt.date(year, month, day)
    except ValueError:  # 31-02-2025, month 13, year 0: an OCR misread, not a date
        raise BillParseError(f"Not a calendar date: {text!r}") from None
