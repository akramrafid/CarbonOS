"""
Phase 04B-R Gate D: verified table cells and typed numeric lookup.

The authority for a number is the ruled cell in the pinned source PDF (or a pipe-delimited demo markdown table),
never a caption snippet, an adjacent text line or whitespace-guessed columns:

- PDF tables come from pdfplumber's ruled-line detection. Cell boundaries are drawn lines in the PDF, so thin-space
  thousand groups ("101 000") stay inside one cell and merged headers are assigned by bounding-box geometry.
- Every cell keeps provenance: source, file SHA-256 (verified before parsing), page, table id, row, column header
  path, raw text, revision flag (r/n), bounding box, unit and status.
- Values are Decimals parsed from the raw text; nothing is rounded, converted or computed. "NA", "-" and empty cells
  are explicit missing values. Text that does not parse cleanly (e.g. "1. 5") is ambiguous, never repaired.
- A lookup resolves only when the query maps to exactly one row and a definite column set with a known unit.
  Otherwise it returns ambiguous / missing / unresolved so the caller can ask for clarification or show sources only.

Lookups only see documents that already appear in the caller's authorized hits, and only the chunks that the
caller's QueryContext authorizes can be cited.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
from dataclasses import dataclass, field, replace
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Dict, Iterable, List, Literal, Optional, Sequence, Tuple

TABLE_EXTRACTION_VERSION = "pdfplumber_ruled_cells/04br.1"

CellKind = Literal["point", "range", "missing", "text", "empty"]
ResolutionStatus = Literal["not_numeric", "resolved", "ambiguous", "missing_value", "unresolved"]

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_CAPTION_RE = re.compile(r"^\s*TABLE\s+(\d+\.\d+)\b", re.I)
_FLAG_RE = re.compile(r"^([rn])\s*(?=[\d±<-])")
_POINT_RE = re.compile(r"^-?(?:\d{1,3}(?: \d{3})+|\d+)(?:\.\d+)?$")
_RANGE_RE = re.compile(
    r"^(?:±\s*)?[+-]?\s?\d+(?:\.\d+)?\s*(?:%\s*)?(?:(?:[-–]|to)\s*[+-]?\s?\d+(?:\.\d+)?\s*%?)?$|^less than \d+(?:\.\d+)?\s*%$",
    re.I,
)
_MISSING = {"NA", "N/A", "-", "–", "—"}
_UNIT_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"TJ\s*/\s*Gg", re.I), "TJ/Gg"),
    (re.compile(r"kg\s*/\s*GJ", re.I), "kg/GJ"),
    (re.compile(r"kg\s*/\s*TJ|kg of greenhouse gas per TJ", re.I), "kg/TJ"),
    (re.compile(r"\(\s*%\s*\)", re.I), "%"),
)
_DIMENSIONLESS_HEADER_RE = re.compile(r"\bgwp\b|oxidation\s+factor", re.I)
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:\.(?=\s|$))?")
_ROW_STOP = {"and", "of", "the", "a", "an", "for", "in", "on", "with", "or"}
_FOOTNOTE_TAIL_RE = re.compile(r"(?:\s*(?<![-\d])\d{1,2}(?:\s*,\s*\d{1,2})*|\s*[０-９]+|\s*\([a-z]\))$")


# ----------------------------------------------------------------------------------------------
# Data model
# ----------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class TableCell:
    table_id: str
    source_id: str
    file_sha256: str
    page: Optional[int]
    row_index: int
    row_group: str
    row_label: str
    column_index: int
    column_header: str
    raw_value: str
    kind: CellKind
    qualifier: Optional[str]
    value: Optional[Decimal]
    unit: Optional[str]
    bbox: Optional[Tuple[float, float, float, float]]
    demo: bool = False

    @property
    def is_missing(self) -> bool:
        return self.kind in ("missing", "empty")


@dataclass(frozen=True)
class VerifiedTable:
    table_id: str
    caption: str
    source_id: str
    file_sha256: str
    page: Optional[int]
    numeric_columns: Tuple[int, ...]
    headers: Dict[int, str]
    units: Dict[int, Optional[str]]
    rows: Tuple[Tuple[str, str], ...]  # (row_group, row_label) per data row
    cells: Tuple[TableCell, ...]
    demo: bool = False

    def row_cells(self, row_index: int) -> List[TableCell]:
        return [c for c in self.cells if c.row_index == row_index]


@dataclass
class TableResolution:
    status: ResolutionStatus
    cells: List[TableCell] = field(default_factory=list)
    table: Optional[VerifiedTable] = None
    reason: str = ""
    candidates: List[str] = field(default_factory=list)
    missing_entities: List[str] = field(default_factory=list)  # Latin-script entity words absent from a named table


# ----------------------------------------------------------------------------------------------
# Cell parsing
# ----------------------------------------------------------------------------------------------
def _clean(text: Optional[str]) -> str:
    return re.sub(r"\s+", " ", (text or "").replace(" ", " ")).strip()


def parse_cell_text(text: Optional[str]) -> Tuple[CellKind, str, Optional[str], Optional[Decimal]]:
    """Return (kind, raw_value_without_flag, qualifier, point_value). Never repairs malformed numbers."""
    raw = _clean(text)
    if not raw:
        return "empty", "", None, None
    if raw.upper() in _MISSING:
        return "missing", raw, None, None
    qualifier = None
    m = _FLAG_RE.match(raw)
    if m:
        qualifier = m.group(1)
        raw = raw[m.end():].strip()
    if _POINT_RE.match(raw):
        try:
            return "point", raw, qualifier, Decimal(raw.replace(" ", ""))
        except InvalidOperation:  # pragma: no cover - regex guarantees a decimal
            return "text", raw, qualifier, None
    if _RANGE_RE.match(raw):
        return "range", raw, qualifier, None
    return "text", raw, qualifier, None


def _unit_from(text: str) -> Optional[str]:
    for pattern, unit in _UNIT_PATTERNS:
        if pattern.search(text):
            return unit
    return None


def _strip_footnote(label: str) -> str:
    return _FOOTNOTE_TAIL_RE.sub("", label).strip()


# ----------------------------------------------------------------------------------------------
# PDF extraction
# ----------------------------------------------------------------------------------------------
_CACHE: Dict[str, Dict[int, List[VerifiedTable]]] = {}
_CACHE_LOCK = threading.Lock()


def _is_rotated(page, bbox) -> bool:
    try:
        chars = page.crop(bbox).chars
    except ValueError:
        return False
    return bool(chars) and sum(1 for c in chars if not c.get("upright", True)) > len(chars) / 2


def _cell_text(page, bbox) -> str:
    try:
        return _clean(page.crop(bbox).extract_text(x_tolerance=1.5, y_tolerance=4))
    except ValueError:
        return ""


def _extract_page_tables(page, page_no: int, source_id: str, file_sha256: str) -> List[VerifiedTable]:
    tables: List[VerifiedTable] = []
    for t in page.find_tables():
        grid = t.extract(x_tolerance=1.5, y_tolerance=4)
        if not grid or not grid[0] or not grid[0][0]:
            continue
        caption = _clean(grid[0][0])
        cap = _CAPTION_RE.match(caption)
        if not cap:
            continue
        table_id = f"TABLE {cap.group(1)}"
        ncols = len(grid[0])
        parsed = [[parse_cell_text(c) if c is not None else None for c in row] for row in grid]

        def is_value(p) -> bool:
            return p is not None and p[0] in ("point", "range")

        first_data = next((i for i in range(1, len(grid)) if any(is_value(p) for p in parsed[i][1:])), None)
        if first_data is None:
            continue
        data_rows = range(first_data, len(grid))
        # Numeric columns: most non-empty data cells hold values or explicit missing markers.
        numeric_cols: List[int] = []
        for j in range(1, ncols):
            vals = [parsed[i][j] for i in data_rows if parsed[i][j] is not None and parsed[i][j][0] != "empty"]
            good = [p for p in vals if p[0] in ("point", "range", "missing")]
            if vals and len(good) * 2 > len(vals):
                numeric_cols.append(j)
        if not numeric_cols:
            continue
        label_cols = [j for j in range(ncols) if j < numeric_cols[0]]

        def label_only(i: int) -> bool:
            row = grid[i]
            return (any(_clean(row[j]) for j in label_cols if row[j] is not None)
                    and all(row[j] is None or not _clean(row[j]) for j in numeric_cols))

        # Section rows directly above the first data row ("Liquid Fuels") are not column headers.
        header_end = first_data
        while header_end - 1 > 0 and label_only(header_end - 1):
            header_end -= 1
        initial_section = " ".join(_clean(grid[header_end][j]) for j in label_cols
                                   if header_end < first_data and grid[header_end][j]) if header_end < first_data else ""

        # Column geometry from data-row cell boxes; header path = every header cell covering the column centre.
        centers: Dict[int, float] = {}
        for j in numeric_cols:
            boxes = [t.rows[i].cells[j] for i in data_rows if t.rows[i].cells[j] is not None]
            if boxes:
                centers[j] = sum((b[0] + b[2]) / 2 for b in boxes) / len(boxes)
        header_top = t.rows[0].cells[0][3] if t.rows[0].cells[0] else t.bbox[1]
        data_top = t.rows[header_end].bbox[1]
        header_cells = [
            (b, _cell_text(page, b)) for b in t.cells
            if b[1] >= header_top - 0.5 and b[3] <= data_top + 0.5
        ]
        headers: Dict[int, str] = {}
        units: Dict[int, Optional[str]] = {}
        percent_note = "expressed as percent" in _norm(page.extract_text() or "")
        for j in numeric_cols:
            cx = centers.get(j)
            parts = [txt for b, txt in sorted(header_cells, key=lambda x: (x[0][1], x[0][0]))
                     if cx is not None and b[0] <= cx <= b[2] and txt]
            headers[j] = " / ".join(dict.fromkeys(parts))
            unit = _unit_from(headers[j]) or _unit_from(caption)
            if unit is None and _DIMENSIONLESS_HEADER_RE.search(headers[j]):
                unit = ""
            if unit is None and "confidence interval" in _norm(headers[j]) and percent_note:
                unit = "%"  # the header has no unit; the note under the table states it
            units[j] = unit
        # Interval bounds (Lower/Upper/Minimum/Maximum) share the unit of the value they bound.
        for group in column_groups(numeric_cols, headers):
            for j in group[1:]:
                if units[j] is None:
                    units[j] = units[group[0]]

        label_centers: Dict[int, float] = {}
        for j in label_cols:
            boxes = [t.rows[i].cells[j] for i in range(len(grid)) if t.rows[i].cells[j] is not None]
            if boxes:
                label_centers[j] = min((b[0] + b[2]) / 2 for b in boxes)

        def spanned_from_left(i: int, j: int) -> bool:
            left = [t.rows[i].cells[k] for k in range(j) if t.rows[i].cells[k] is not None]
            return bool(left) and j in label_centers and left[-1][2] > label_centers[j]

        rows: List[Tuple[str, str]] = []
        cells: List[TableCell] = []
        section = initial_section
        carried: Dict[int, str] = {}
        for i in data_rows:
            row = grid[i]
            labels: List[str] = []
            for j in label_cols:
                bbox = t.rows[i].cells[j]
                if row[j] is None:
                    if spanned_from_left(i, j):  # horizontally merged with the label to its left
                        carried[j] = ""
                    elif carried.get(j):  # vertically merged: carry the label from the row above
                        labels.append(carried[j])
                    continue
                text = _clean(row[j])
                if text and bbox is not None and _is_rotated(page, bbox):
                    text = ""  # rotated group labels come out reversed; never used as a row key
                carried[j] = text
                if text:
                    labels.append(text)
            has_values = any(row[j] is not None and parsed[i][j][0] != "empty" for j in numeric_cols)
            if not has_values:
                text = " ".join(labels)
                if text and len(text) <= 60 and not text.lower().startswith(("note", "source")):
                    section = text  # section rows such as "Liquid Fuels", "Natural Gas", "CH4"
                continue
            if not labels:
                continue
            row_label = labels[-1]
            row_group = " / ".join(p for p in [section, *labels[:-1]] if p)
            r_index = len(rows)
            rows.append((row_group, row_label))
            for j in numeric_cols:
                if row[j] is None:
                    continue
                kind, raw, qualifier, value = parsed[i][j]
                bbox = t.rows[i].cells[j]
                unit = units[j]
                if unit is None and raw.endswith("%"):
                    unit = "%"
                cells.append(TableCell(
                    table_id=table_id, source_id=source_id, file_sha256=file_sha256, page=page_no,
                    row_index=r_index, row_group=row_group, row_label=row_label, column_index=j,
                    column_header=headers[j], raw_value=raw, kind=kind, qualifier=qualifier, value=value,
                    unit=unit, bbox=tuple(round(v, 1) for v in bbox) if bbox else None,
                ))
        _flag_inconsistent_intervals(cells, numeric_cols, headers)
        tables.append(VerifiedTable(
            table_id=table_id, caption=caption, source_id=source_id, file_sha256=file_sha256, page=page_no,
            numeric_columns=tuple(numeric_cols), headers=headers, units=units, rows=tuple(rows),
            cells=tuple(cells),
        ))
    return tables


def _flag_inconsistent_intervals(cells: List[TableCell], numeric_cols: Sequence[int], headers: Dict[int, str]) -> None:
    """A default/lower/upper triple must satisfy lower <= default <= upper; otherwise mark it ambiguous."""
    by_pos = {(c.row_index, c.column_index): i for i, c in enumerate(cells)}
    for group in column_groups(numeric_cols, headers):
        lower = [j for j in group if _bound_of(headers[j]) == "lower"]
        upper = [j for j in group if _bound_of(headers[j]) == "upper"]
        if not (lower and upper):
            continue
        for r in {c.row_index for c in cells}:
            trio = (group[0], lower[0], upper[0])
            if not all((r, j) in by_pos for j in trio):
                continue
            d, lo, hi = (cells[by_pos[(r, j)]] for j in trio)
            if any(c.kind != "point" for c in (d, lo, hi)):
                continue
            if not (lo.value <= d.value <= hi.value):
                for j in trio:
                    idx = by_pos[(r, j)]
                    cells[idx] = replace(cells[idx], kind="text")


STORED_TABLES = Path(__file__).resolve().parent / "corpus" / "official" / "tables.json"


def _pack(t: VerifiedTable) -> dict:
    """Without what the reader of the file knows already: source, hash and page."""
    return {"id": t.table_id, "caption": t.caption, "numeric": t.numeric_columns, "headers": sorted(t.headers.items()), "units": sorted(t.units.items()),
            "rows": t.rows, "cells": [[c.row_index, c.row_group, c.row_label, c.column_index, c.column_header, c.raw_value, c.kind, c.qualifier,
                                       None if c.value is None else str(c.value), c.unit, c.bbox] for c in t.cells]}


def _unpack(d: dict, page: int, source_id: str, sha256: str) -> VerifiedTable:
    cells = tuple(TableCell(d["id"], source_id, sha256, page, *c[:8], None if c[8] is None else Decimal(c[8]), c[9], tuple(c[10]) if c[10] else None)
                  for c in d["cells"])
    return VerifiedTable(d["id"], d["caption"], source_id, sha256, page, tuple(d["numeric"]), dict(map(tuple, d["headers"])),
                         dict(map(tuple, d["units"])), tuple(map(tuple, d["rows"])), cells)


def _stored_pages(sha256: str) -> Dict[str, list]:
    """Tables read from the pinned file earlier, by `python -m esg_rag.table_cells`; a test compares them with a new reading.
    Reading them from the PDF takes seconds, and the person who asks first would wait for it."""
    try:
        stored = json.loads(STORED_TABLES.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return stored["files"].get(sha256, {}) if stored.get("version") == TABLE_EXTRACTION_VERSION else {}


def load_pdf_tables(path: Path, *, source_id: str, expected_sha256: str, pages: Iterable[int]) -> Dict[int, List[VerifiedTable]]:
    """Verified tables for the requested pages of a pinned PDF. Fails closed (no tables) when the bytes differ."""
    wanted = sorted(set(pages))
    with _CACHE_LOCK:
        cached = _CACHE.setdefault(expected_sha256, {})
        todo = [p for p in wanted if p not in cached]
        if todo:
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != expected_sha256:
                return {}
            stored = _stored_pages(expected_sha256)
            cached.update({p: [_unpack(t, p, source_id, expected_sha256) for t in stored[str(p)]] for p in todo if str(p) in stored})
            todo = [p for p in todo if p not in cached]
        if todo:
            import pdfplumber  # lazy: only needed when a numeric question reaches an official table

            try:
                with pdfplumber.open(str(path)) as pdf:
                    for p in todo:
                        cached[p] = (
                            _extract_page_tables(pdf.pages[p - 1], p, source_id, expected_sha256)
                            if 1 <= p <= len(pdf.pages) else []
                        )
            except Exception:  # malformed PDF: no verified tables, so numeric answers fall back to source-only
                for p in todo:
                    cached[p] = []
        return {p: cached.get(p, []) for p in wanted}


# ----------------------------------------------------------------------------------------------
# Markdown (demo) tables
# ----------------------------------------------------------------------------------------------
def parse_markdown_tables(text: str, *, table_id: str, source_id: str, file_sha256: str) -> List[VerifiedTable]:
    """Pipe tables only (header row + separator row); anything else is not a table."""
    lines = text.splitlines()
    out: List[VerifiedTable] = []
    i = 0
    while i + 1 < len(lines):
        head, sep = lines[i].strip(), lines[i + 1].strip()
        if head.startswith("|") and re.fullmatch(r"\|(?:\s*:?-{3,}:?\s*\|)+", sep):
            header = [_clean(h) for h in head.strip("|").split("|")]
            body = []
            k = i + 2
            while k < len(lines) and lines[k].strip().startswith("|"):
                body.append([_clean(c) for c in lines[k].strip().strip("|").split("|")])
                k += 1
            out.append(_markdown_table(header, body, table_id, source_id, file_sha256))
            i = k
        else:
            i += 1
    return out


def _markdown_table(header, body, table_id, source_id, file_sha256) -> VerifiedTable:
    numeric_cols = []
    for j in range(1, len(header)):
        vals = [parse_cell_text(r[j].replace(",", " ")) for r in body if j < len(r)]
        if vals and sum(1 for v in vals if v[0] in ("point", "missing")) * 2 > len(vals):
            numeric_cols.append(j)
    headers = {j: header[j] for j in numeric_cols}
    units: Dict[int, Optional[str]] = {}
    for j in numeric_cols:
        unit = _unit_from(header[j])
        units[j] = unit if unit is not None else ("" if _DIMENSIONLESS_HEADER_RE.search(header[j]) else None)
    rows, cells = [], []
    for r_index, r in enumerate(body):
        rows.append(("", r[0]))
        for j in numeric_cols:
            if j >= len(r):
                continue
            kind, _, qualifier, value = parse_cell_text(r[j].replace(",", " "))
            cells.append(TableCell(
                table_id=table_id, source_id=source_id, file_sha256=file_sha256, page=None, row_index=r_index,
                row_group="", row_label=r[0], column_index=j, column_header=header[j], raw_value=r[j], kind=kind,
                qualifier=qualifier, value=value, unit=units[j], bbox=None, demo=True,
            ))
    return VerifiedTable(table_id=table_id, caption=table_id, source_id=source_id, file_sha256=file_sha256, page=None,
                         numeric_columns=tuple(numeric_cols), headers=headers, units=units, rows=tuple(rows),
                         cells=tuple(cells), demo=True)


# ----------------------------------------------------------------------------------------------
# Query interpretation
# ----------------------------------------------------------------------------------------------
_TABLE_REF_RE = re.compile(r"(?:table|টেবিল|সারণি)\s*(\d+\.\d+)", re.I)
# A value request names a measured quantity; "default methods" or a bare "lower"/"upper" does not.
_NUMERIC_INTENT = (
    "value", "factor", "ncv", "calorific", "carbon content", "efficienc", "uncertaint", "confidence", "interval",
    "gwp", "how much", "কত", "ফ্যাক্টর", "ক্যালোরিফিক", "কনটেন্ট", "দক্ষতা", "অনিশ্চয়তা",
    "জিডব্লিউপি",
)
# Words describing what is asked or where, not which row: excluded when looking for a missing row entity.
_QUESTION_VOCAB = {
    "what", "which", "does", "do", "is", "are", "give", "given", "list", "listed", "report", "reported", "apply",
    "applies", "used", "burned", "according", "default", "value", "values", "ncv", "net", "calorific", "carbon",
    "content", "emission", "emissions", "factor", "factors", "effective", "co2", "ch4", "n2o", "table", "ipcc",
    "lower", "upper", "limit", "limits", "confidence", "interval", "average", "minimum", "maximum", "efficiency",
    "efficiencies", "capture", "uncertainty", "range", "gwp", "sector", "sectors", "source", "sources", "industrial",
    "industries", "industry", "energy", "commercial", "institutional", "residential", "utility", "utilities",
    "manufacturing", "construction", "plant", "plants", "fuel", "fuels", "guidelines", "the", "for", "of", "in",
    "and", "with", "its", "per", "kg", "tj", "gj", "gg", "demo", "summary", "column", "row", "year", "years",
    "how", "much", "many", "a", "an", "to", "on", "at", "as", "by", "from", "under", "stationary", "combustion",
}
_GAS_TERMS = {"co2": ("co2", "carbon dioxide", "কার্বন ডাইঅক্সাইড"), "ch4": ("ch4", "methane", "মিথেন"),
              "n2o": ("n2o", "nitrous oxide", "নাইট্রাস")}
_MEASURE_TERMS = {
    "net calorific": ("ncv", "net calorific", "calorific", "ক্যালোরিফিক"),
    "carbon content": ("carbon content", "কার্বন কনটেন্ট"),
    "oxidation": ("oxidation", "অক্সিডেশন"),
    "emission factor": ("emission factor", "নির্গমন ফ্যাক্টর"),
    "efficiency": ("efficienc", "দক্ষতা"),
    "confidence interval": ("confidence interval", "95%", "আস্থা ব্যবধান"),
    "surveys": ("survey", "সার্ভে", "জরিপ"),
    "extrapolation": ("extrapolation", "এক্সট্রাপোলেশন"),
    "well developed": ("well developed", "well-developed", "উন্নত"),
    "less developed": ("less developed", "less-developed", "অনুন্নত"),
    "sar": (" sar ", "(sar"), "ar4": ("ar4", "এআর৪"), "ar5": ("ar5", "এআর৫"), "ar6": ("ar6", "এআর৬"),
}
_BOUND_TERMS = {
    "lower": ("lower", "নিম্ন"), "upper": ("upper", "উচ্চ"),
    "minimum": ("minimum", " min ", "সর্বনিম্ন"), "maximum": ("maximum", " max ", "সর্বোচ্চ"),
    "average": ("average", "mean", "গড়"),
}
_INTERVAL_WORDS = ("confidence", "interval", "limits", "range", "95%", "আস্থা", "পরিসর", "সীমা")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").translate(_BN_DIGITS).lower()).strip()


def _facets(text: str, table: Dict[str, Tuple[str, ...]]) -> set:
    t = f" {_norm(text)} "
    return {k for k, words in table.items() if any(w in t for w in words)}


def _bound_of(header: str) -> Optional[str]:
    leaf = _norm(header.split(" / ")[-1]) if header else ""
    for name in ("lower", "upper", "minimum", "maximum"):
        if leaf.startswith(name):
            return name
    return None


def column_groups(numeric_cols: Sequence[int], headers: Dict[int, str]) -> List[List[int]]:
    """A value column starts a group; the bound columns (Lower/Upper/Min/Max) that follow belong to it."""
    groups: List[List[int]] = []
    for j in numeric_cols:
        if _bound_of(headers.get(j, "")) and groups:
            groups[-1].append(j)
        else:
            groups.append([j])
    return groups


_EXPLAINS = re.compile(r"\bwhy\b|\bhow\s+(?!much|many)|\bdiffer\b|কেন|কীভাবে|কিভাবে|কী ঘটে")
_HOW_MUCH = re.compile(r"\bhow\s+(?:much|many)\b|\bwhat\b[^?]*\b(?:value|factor|ncv|content|limit)s?\b|কত")


def has_numeric_intent(query: str) -> bool:
    """The question asks for a value; a bare table reference ("Table 1.1 defines ...") is not enough."""
    q = f" {_norm(query)} "
    if _EXPLAINS.search(q) and not _HOW_MUCH.search(q):
        return False  # "why do emission factors depend on the technology" asks for a reason, not for a factor
    return any(w in q for w in _NUMERIC_INTENT) or re.search(r"(?<![ঀ-৿])মান(?![ঀ-৿])", q) is not None  # not অনুমান


def asks_how_much(query: str) -> bool:
    """Also "what is the lower limit", which names no quantity a table is searched for."""
    return has_numeric_intent(query) or _HOW_MUCH.search(_norm(query)) is not None


def named_table(query: str) -> Optional[str]:
    m = _TABLE_REF_RE.search(_norm(query))
    return f"TABLE {m.group(1)}" if m else None


def _query_tokens(query: str) -> set:
    from .bilingual_retrieval import bilingual_tokenize

    toks = set(bilingual_tokenize(query, expand_glossary=True))
    toks |= set(re.findall(r"[a-z0-9]+", _norm(query)))
    return toks | {part for t in toks for part in re.split(r"[-/]", t) if part}  # সাব-বিটুমিনাস -> sub-bituminous -> sub, bituminous


def _row_key_tokens(label: str) -> List[str]:
    """Required row words: long descriptive labels use their head phrase; size qualifiers ("3MW") are optional."""
    base = _strip_footnote(label)
    if len(base) > 40 and "(" in base:
        base = base.split("(", 1)[0]
    toks = [t for t in _TOKEN_RE.findall(_norm(base)) if t not in _ROW_STOP]
    return [t for t in toks if not re.search(r"\d", t) or re.fullmatch(r"[a-z]+\d", t)]


def _compound_conflict(query: str, label: str) -> bool:
    """A query compound ("hydrogen-fired") that only partly appears in the row ("Gas-Fired") is a different entity."""
    row = _norm(label)
    for comp in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)+", _norm(query)):
        parts = comp.split("-")
        present = [p for p in parts if re.search(r"(?<![a-z0-9])" + re.escape(p), row)]
        if present and len(present) < len(parts) and comp not in row:
            return True
    return False


def _missing_entities(query: str, tables: Sequence[VerifiedTable]) -> List[str]:
    """Latin-script words naming the asked row that occur nowhere in the named tables' rows, captions or headers."""
    vocab = set()
    for t in tables:
        vocab.update(re.findall(r"[a-z0-9]+", _norm(" ".join([t.caption, *t.headers.values(), *[f"{g} {l}" for g, l in t.rows]]))))
    labels = [_norm(f"{g} {l}") for t in tables for g, l in t.rows] + [_norm(t.caption) for t in tables]
    acronyms = {a.lower() for a in re.findall(r"\b[A-Z]{2,6}\b", query)}
    words = re.findall(r"[a-z][a-z0-9\-]+", _norm(re.sub(r"[ঀ-৿]+", " ", query)))
    missing = []
    for w in words:
        for part in w.split("-"):
            if len(part) < 3 or part in _QUESTION_VOCAB or re.fullmatch(r"\d+(\.\d+)?", part):
                continue
            if part in acronyms and any(_is_initialism(part, lab) for lab in labels):
                continue  # "IGCC" abbreviates "Integrated gasification combined cycle"
            stem = part[:6]
            if not any(v.startswith(stem) for v in vocab) and part not in missing:
                missing.append(part)
    if not words or not re.search(r"\([^)]*[A-Za-z]", query):  # Bangla names, unless the English one is given in brackets
        from .evidence_sufficiency import content_words
        for word, forms in content_words(query):
            english = [f for f in forms if re.match(r"[a-z]", f)]
            if re.match(r"[ঀ-৿]", word) and not any(v.startswith(e[:6]) for e in english for v in vocab):
                missing.append(word)
    return missing


def _is_initialism(acronym: str, label: str) -> bool:
    words = re.findall(r"[a-z]+", label)
    initials = "".join(w[0] for w in words)
    return len(acronym) >= 2 and acronym in initials


def _token_matches(row_tok: str, qtoks: set) -> bool:
    if row_tok.endswith("."):  # printed abbreviation, e.g. "Sub-bit."
        stem = row_tok[:-1]
        return any(q.startswith(stem) for q in qtoks)
    if row_tok in qtoks:
        return True
    singular = row_tok[:-1] if row_tok.endswith("s") and len(row_tok) > 3 else row_tok
    return singular in qtoks or f"{singular}s" in qtoks


def _row_score(table: VerifiedTable, r_index: int, qtoks: set, query: str = "") -> Optional[int]:
    group, label = table.rows[r_index]
    key = _row_key_tokens(label)
    if not key or not all(_token_matches(t, qtoks) for t in key):
        return None
    if query and _norm(_strip_footnote(label)) not in _norm(query) and _compound_conflict(query, f"{group} {label}"):
        return None
    asked, under = _facets(query, _GAS_TERMS), _facets(group, _GAS_TERMS)
    if asked and under and not asked & under:
        return None  # "Austria" under CH4 does not answer a question about N2O
    group_hits = sum(1 for t in _row_key_tokens(group) if _token_matches(t, qtoks))
    return len(key) * 10 + group_hits


def _caption_affinity(table: VerifiedTable, qtoks: set) -> int:
    words = {w for w in re.findall(r"[a-z0-9]+", _norm(table.caption)) if len(w) > 3}
    return sum(1 for w in words if w in qtoks)


def _select_columns(table: VerifiedTable, query: str) -> Optional[List[int]]:
    q = _norm(query)
    gases = _facets(q, _GAS_TERMS)
    measures = _facets(q, _MEASURE_TERMS)
    bounds = _facets(q, _BOUND_TERMS)
    wants_interval = any(w in q for w in _INTERVAL_WORDS)
    groups = column_groups(table.numeric_columns, table.headers)
    # A gas named as a row ("Methane" in a GWP table) is the row, not a column requirement.
    row_text = " ".join(_norm(f"{group} {label}") for group, label in table.rows)  # Table 2.14 has CH4 and N2O as row groups
    gases = {g for g in gases if not any(term in row_text for term in _GAS_TERMS[g])}
    if not any(_facets(h, _GAS_TERMS) for h in table.headers.values()):
        gases -= _facets(table.caption, _GAS_TERMS)  # "CO2 EMISSION FACTORS" in the caption covers every column
    # A question about a gas or a measured quantity can only be answered by a column whose header names it.
    if gases:
        groups = [g for g in groups if _facets(table.headers[g[0]], _GAS_TERMS) & gases]
    scored = [(len(_facets(table.headers[g[0]], _MEASURE_TERMS) & measures), g) for g in groups]
    if measures and scored:
        best = max(s for s, _ in scored)
        groups = [g for s, g in scored if s == best and s > 0]
    if len(groups) != 1:
        return None
    group = groups[0]
    value_col, bound_cols = group[0], group[1:]
    explicit = {b for b in bounds if b != "average"}
    if explicit:
        return [value_col] + [j for j in bound_cols if _bound_of(table.headers[j]) in explicit]
    if wants_interval or "average" in bounds:
        return [value_col] + bound_cols
    return [value_col]


def resolve(query: str, tables: Sequence[VerifiedTable]) -> TableResolution:
    """Map a query to exactly one verified row and column set, or explain why it cannot."""
    if not has_numeric_intent(query) or not tables:
        return TableResolution(status="not_numeric", reason="no numeric intent or no verified table in scope")
    named = _TABLE_REF_RE.search(_norm(query))
    if named:
        tables = [t for t in tables if t.table_id == f"TABLE {named.group(1)}"]
        if not tables:
            return TableResolution(status="unresolved", reason=f"TABLE {named.group(1)} is not a verified table in the retrieved sources")
    qtoks = _query_tokens(query)

    candidates: List[Tuple[int, VerifiedTable, int]] = []
    for t in tables:
        for r in range(len(t.rows)):
            s = _row_score(t, r, qtoks, query)
            if s is not None:
                candidates.append((s, t, r))
    # "CH4 emission factor for boilers": in the tables by technology a row stands under each fuel, and no fuel was named.
    if not named and candidates and all(_fuel_left_open(t, r, qtoks) for _, t, r in candidates):
        return TableResolution(status="ambiguous", reason="the name covers several rows",
                               candidates=sorted({f"{t.table_id}: {' / '.join(x for x in t.rows[r] if x)}" for _, t, r in candidates})[:8])
    if not candidates:
        missing = _missing_entities(query, tables) if named else []
        if 0 < len(missing) <= 3:  # more than three: the sentence is about the table, not about one row of it
            return TableResolution(status="unresolved", table=tables[0], reason="no row for the requested entity",
                                   missing_entities=missing)
        broad = [] if named else _part_of_names(query, tables, qtoks)
        if broad:
            return TableResolution(status="ambiguous", reason="the name covers several rows", candidates=broad[:8])
        partial = _partial_row_matches(tables, qtoks) if (named or _facets(query, _MEASURE_TERMS)) else []
        if len(partial) >= 2:
            return TableResolution(status="ambiguous", reason="several rows match the requested entity", candidates=partial[:8])
        return TableResolution(status="unresolved", reason="no table row matches the requested entity")

    # Most specific row per table page, kept only when the asked column exists there.
    best_by_table: Dict[Tuple[str, Optional[int]], List[Tuple[int, VerifiedTable, int]]] = {}
    for c in candidates:
        best_by_table.setdefault((c[1].table_id, c[1].page), []).append(c)
    viable = []
    for group in best_by_table.values():
        top = max(c[0] for c in group)
        tops = [c for c in group if c[0] == top]
        # "2-Stroke Lean Burn and 4-Stroke Lean Burn": rows named word for word go before rows that share their words.
        literal = _rows_named_in_full(query, group)
        several = len({c[1].rows[c[2]][1] for c in literal}) > 1
        tops = literal if several else [c for c in tops if c in literal] or tops
        cols = _select_columns(tops[0][1], query)
        if cols:
            labels = sorted({c[1].rows[c[2]][1] for c in tops})
            printed = {tuple((c.raw_value, c.unit) for c in row[1].row_cells(row[2]) if c.column_index in cols) for row in tops}
            if len(labels) == 1 and len(printed) > 1:  # the same label under two headings ("Finland" for CH4 and for N2O)
                labels = sorted({" / ".join(x for x in row[1].rows[row[2]] if x) for row in tops})
            both = [c[2] for c in literal] if len({c[1].rows[c[2]][1] for c in literal}) == len(literal) > 1 else []
            viable.append((top, _caption_affinity(tops[0][1], qtoks), tops[0][1], tops[0][2], cols, labels, both))
    if not viable:
        return TableResolution(status="unresolved", table=candidates[0][1], reason="the requested column is not determinable")
    best = max((v[0], v[1]) for v in viable)
    viable = [v for v in viable if (v[0], v[1]) == best]
    if len(viable) > 1 and len({(v[2].table_id, v[2].rows[v[3]][1]) for v in viable}) > 1:
        # Several tables match. If they all print the same value and unit for the asked cells, the answer is not
        # ambiguous: quote the first table and say the others agree. Otherwise ask which table or sector.
        signatures = {tuple((c.raw_value, c.unit) for c in v[2].row_cells(v[3]) if c.column_index in v[4]) for v in viable}
        if len(signatures) > 1:
            return TableResolution(status="ambiguous", reason="the entity appears in several tables; name the table or sector",
                                   candidates=sorted({f"{v[2].table_id} ({v[2].caption[:90]}): {v[2].rows[v[3]][1]}" for v in viable}))
        viable = sorted(viable, key=lambda v: (v[2].table_id, v[2].page or 0))
        agreeing = sorted({v[2].table_id for v in viable[1:]} - {viable[0][2].table_id})
        if agreeing:
            reason = "identical value in " + ", ".join(agreeing)
            t0, r0, cols0 = viable[0][2], viable[0][3], viable[0][4]
            cells0 = [c for c in t0.row_cells(r0) if c.column_index in cols0]
            if cells0 and not any(c.is_missing or c.kind == "text" or c.unit is None for c in cells0):
                return TableResolution(status="resolved", table=t0, cells=cells0, reason=reason)
    _, _, t, r, cols, labels, both = viable[0]
    if both:
        cells = [c for row in both for c in t.row_cells(row) if c.column_index in cols]
        if cells and all(c.kind in ("point", "range") and c.unit is not None for c in cells):
            return TableResolution(status="resolved", table=t, cells=cells, reason="several rows were named")
    if len(labels) > 1:
        return TableResolution(status="ambiguous", reason="several rows in the table match equally",
                               candidates=[f"{t.table_id}: {lab}" for lab in labels])
    cells = [c for c in t.row_cells(r) if c.column_index in cols]
    if not cells:
        return TableResolution(status="unresolved", table=t, reason="no cell at the requested row and column")
    # "What minimum and maximum": the asked cells decide, not the average that is always read with them.
    bounds = _facets(query, _BOUND_TERMS) - {"average"}
    asked = [c for c in cells if _bound_of(c.column_header) in bounds]
    if all(c.is_missing for c in asked or cells):
        return TableResolution(status="missing_value", table=t, cells=asked or cells,
                               reason="the source table reports no value for this row and column")
    present = [c for c in cells if not c.is_missing]
    if any(c.kind == "text" for c in present):
        return TableResolution(status="unresolved", table=t, cells=present, reason="the cell text is not a verifiable number")
    if any(c.unit is None for c in present):
        return TableResolution(status="unresolved", table=t, cells=present, reason="the unit is not stated in the table header")
    return TableResolution(status="resolved", table=t, cells=present)


def _rows_named_in_full(query: str, group: Sequence[Tuple[int, VerifiedTable, int]]) -> List[Tuple[int, VerifiedTable, int]]:
    """Rows whose whole label is in the question. A label inside a longer named one ("Coke" in "Petroleum Coke") does not count."""
    q = f" {_norm(query)} "
    named = {}
    for c in group:
        label = _norm(_strip_footnote(c[1].rows[c[2]][1]))
        if label and re.search(rf"(?<![\w-]){re.escape(label)}(?![\w-])", q):
            named.setdefault(label, []).append(c)
    longest = [x for x in named if not any(x != y and x in y for y in named)]
    return [c for x in longest for c in named[x]]


_BROAD = {"coal", "coals", "oil", "oils", "gas", "gases", "wood", "waste", "wastes", "biomass", "boiler", "boilers", "engine",
          "engines", "stove", "stoves", "coke", "kiln", "kilns", "fuel", "fuels"}


_FUEL_NAME = re.compile(r"(?<![a-z])(?:gas|coal|oil|wood|fuel|peat|lignite|anthracite|bitumin|coke|diesel|kerosene|propane|butane|naphtha|waste|biomass)")


def _fuel_left_open(t: VerifiedTable, r: int, qtoks: set) -> bool:
    """A row of a table by technology ("... SOURCE EMISSION FACTORS") whose fuel is only in its heading, and not in the question."""
    group, label = t.rows[r]
    return bool(group and "source emission" in _norm(t.caption) and not _FUEL_NAME.search(_norm(label))
                and not all(_token_matches(g, qtoks) for g in _row_key_tokens(group) if g not in ("fuel", "fuels")))


def _part_of_names(query: str, tables: Sequence[VerifiedTable], qtoks: set) -> List[str]:
    """Rows to choose from when a value is asked and all the question names is a part of row names ("turbines")."""
    from .evidence_sufficiency import content_words
    broad = _broad_name(query, tables, qtoks)
    asked = [forms for _w, forms in content_words(query)]
    if broad or not asked or not (_facets(query, _MEASURE_TERMS) or _facets(query, _GAS_TERMS)):
        return broad
    rows = {f"{t.table_id}: {label}": set(_row_key_tokens(label)) for t in tables for _g, label in t.rows}
    if not all(any(any(_token_matches(tok, forms) for tok in key) for key in rows.values()) for forms in asked):
        return []
    return sorted(name for name, key in rows.items() if any(any(_token_matches(tok, forms) for tok in key) for forms in asked))


def _broad_name(query: str, tables: Sequence[VerifiedTable], qtoks: set) -> List[str]:
    """Rows to choose from when the question names only a family ("coal", "boilers") and asks for one value."""
    if not _facets(query, _MEASURE_TERMS) and not _facets(query, _GAS_TERMS):
        return []
    # The glossary turns one Bangla word into several English ones; only the family words among them name a row.
    asked = {t for t in qtoks if t in _BROAD} - {"fuel", "fuels"}
    other = {t for t in re.findall(r"[a-z]{3,}", _norm(query))} - _BROAD - _QUESTION_VOCAB - {"apply", "applies", "gwp"}
    if not asked or other:
        return []
    rows = {f"{t.table_id}: {label}" for t in tables for _g, label in t.rows if asked & set(_row_key_tokens(label))}
    return sorted(rows) if len(rows) >= 2 else []


def _partial_row_matches(tables: Sequence[VerifiedTable], qtoks: set) -> List[str]:
    """Rows sharing a distinctive token with the query (used to ask for clarification, never to answer)."""
    generic = {"gas", "gases", "oil", "oils", "fuel", "fuels", "other", "coal", "boilers", "default", "total",
               "waste", "wastes", "liquid", "solid", "natural", "products"}
    out = set()
    for t in tables:
        for _group, label in t.rows:
            key = set(_row_key_tokens(label))
            shared = {tok for tok in key if tok in qtoks and tok not in generic and len(tok) >= 4}
            # the query must cover a real share of the row name, not one ordinary word ("combined")
            if shared and len({tok for tok in key if tok in qtoks}) * 2 >= len(key):
                out.add(f"{t.table_id}: {label}")
    return sorted(out)


# ----------------------------------------------------------------------------------------------
# Rendering helpers
# ----------------------------------------------------------------------------------------------
def describe_cell(cell: TableCell) -> str:
    unit = f" {cell.unit}" if cell.unit and not cell.raw_value.endswith(cell.unit) else ""
    flag = f" (flag '{cell.qualifier}')" if cell.qualifier else ""
    where = f"{cell.table_id}, p. {cell.page}" if cell.page else cell.table_id
    row = f"{cell.row_group} / {cell.row_label}" if cell.row_group else cell.row_label
    header = cell.column_header.split(" / ")
    column = " / ".join(header[-2:]) if len(header) > 1 else cell.column_header
    return f"{where} — {row} — {column}: {cell.raw_value}{unit}{flag}"


def number_tokens(raw: str) -> List[str]:
    return re.findall(r"\d+(?:[  ]\d{3})*(?:\.\d+)?", raw)


def store_tables() -> dict:
    import pdfplumber
    files = {}
    for doc in json.loads((STORED_TABLES.parent / "manifest.json").read_text(encoding="utf-8"))["documents"]:
        path = STORED_TABLES.parent / doc["filename"]
        if doc["sha256"] and path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == doc["sha256"]:
            with pdfplumber.open(str(path)) as pdf:
                files[doc["sha256"]] = {str(n): [_pack(t) for t in _extract_page_tables(page, n, "", doc["sha256"])] for n, page in enumerate(pdf.pages, 1)}
    return {"version": TABLE_EXTRACTION_VERSION, "files": files}


if __name__ == "__main__":
    STORED_TABLES.write_text(json.dumps(store_tables(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
