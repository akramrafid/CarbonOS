"""
P04: how well scanned bills are read, measured from pixels.

    python -m esg_rag.doc_eval_pixels --split development --out report.json
    python -m esg_rag.doc_eval_pixels --real tests/fixtures/real_samples --out report.json     # consented real bills, when they exist

Every page is drawn here (five fictional issuers, English, Bangla and Bangla with Latin digits), damaged the way scans and
phone pictures are, and then read by the path an upload takes: the reading process, Tesseract, the layout profile and the
confidence thresholds. No real utility is imitated and no page is a real bill, so the result says how the software behaves
on known input. It does not say how accurate it is on real bills; `real_world` in the report stays NOT_EVALUATED until
at least 200 consented documents of five issuers are present (docs/carbonos-v4/p04/04_OCR_DATASET_AND_EVALUATION.md).

Definitions
  expected   a field that is printed legibly on the page
  proposed   the system shows a value for it
  accepted   proposed without any flag: confidence at or above the field's threshold and no blocking finding on the field.
             In the product a person still confirms every value; "accepted" is what could slip through a careless check
  correct    the value equals the printed one after normalisation, and so does its unit
  not legible the field is absent or covered by a stamp: any accepted value for it is invented
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import random
import re
import statistics
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from . import bill_extract as bx, bill_profiles as bp
from .bill_service import get_field_confidence_threshold
from .doc_eval_dataset import format_indian_comma, to_bn_digits

VERSION = "carbonos.ocr_pixels/p04.1"
SEEDS = {"development": 20261201, "confirmatory": 20261224}
FONT = Path(__file__).resolve().parents[2] / "public/fonts/noto-sans-bengali-d8cebde0.woff2"
QUALITIES = ("clean_300", "scan_200_noise", "fax_150", "low_100", "skew_3", "turned_90", "phone_photo")
LANGUAGES = ("en", "bn", "bn_latin_digits")
CONSUMPTION = {"electricity": "energy.kwh.total", "gas": "gas.volume.corrected"}
CRITICAL = ("energy.kwh.total", "gas.volume.corrected", "period.start", "period.end", "account.number", "meter.serial")
TARGET_REAL_DOCUMENTS, TARGET_REAL_ISSUERS = 200, 5

LABELS = {
    "account.number": ("Account No", "হিসাব নং"), "bill.number": ("Bill No", "বিল নং"), "period.start": ("Period From", "তারিখ হতে"),
    "period.end": ("Period To", "তারিখ পর্যন্ত"), "energy.kwh.total": ("Total Energy", "মোট বিদ্যুৎ"), "demand.kw.max": ("Max Demand", "সর্বোচ্চ চাহিদা"),
    "cost.total": ("Amount Payable", "মোট বিল"), "meter.serial": ("Meter No", "মিটার নং"), "meter.multiplier": ("MF", "গুণক"),
    "gas.volume.measured": ("Measured Volume", "মাপা গ্যাস"), "gas.volume.correction_factor": ("Correction Factor", "সংশোধন গুণক"),
    "gas.volume.corrected": ("Billed Volume", "সংশোধিত গ্যাস"),
}
UNITS = {"energy.kwh.total": "kWh", "demand.kw.max": "kW", "cost.total": "BDT", "gas.volume.measured": "m3", "gas.volume.corrected": "m3"}
# key, name in Latin and Bangla letters, kind, arrangement
ISSUERS = (
    ("synthetic-north-grid", "SYNTHETIC NORTH GRID", "কাল্পনিক উত্তর গ্রিড", "electricity", "rows"),
    ("synthetic-river-power", "SYNTHETIC RIVER POWER", "কাল্পনিক নদী পাওয়ার", "electricity", "two_columns"),
    ("synthetic-hill-electric", "SYNTHETIC HILL ELECTRIC", "কাল্পনিক পাহাড় বিদ্যুৎ", "electricity", "boxed"),
    ("synthetic-delta-gas", "SYNTHETIC DELTA GAS", "কাল্পনিক ডেল্টা গ্যাস", "gas", "rows"),
    ("synthetic-coast-gas", "SYNTHETIC COAST GAS", "কাল্পনিক উপকূল গ্যাস", "gas", "boxed"),
)


def _keys(kind: str) -> Tuple[str, ...]:
    head = ("account.number", "bill.number", "period.start", "period.end", "meter.serial")
    return head + (("meter.multiplier", "demand.kw.max", "energy.kwh.total", "cost.total") if kind == "electricity" else
                   ("gas.volume.measured", "gas.volume.correction_factor", "gas.volume.corrected", "cost.total"))


def profiles() -> List[Tuple[str, dict]]:
    params, groups, rulesets = bp.repo_catalog(bp.PROFILE_DIR)
    out = []
    for key, latin, bangla, kind, _ in ISSUERS:
        fields = []
        for k in _keys(kind):
            hint = {"anchor": list(LABELS[k])}
            if k in ("account.number", "bill.number", "meter.serial"):
                hint["take"] = "value"
            fields.append({"key": k, "required": k in CRITICAL, "hints": [hint], **({"unit": UNITS[k]} if k in UNITS else {})})
        raw = {"schema": "carbonos.bill_profile/1", "profile_key": key, "issuer": f"{latin} (fictional, for tests)",
               "document_type": "electricity_ht" if kind == "electricity" else "gas", "layout_version": "p04", "languages": ["en", "bn"],
               "effective_from": "2025-01-01", "detect": {"any_of": [latin, bangla.split(" ", 1)[1]]}, "sections": {"meter": {"repeat_anchor": list(LABELS["meter.serial"])}},
               "fields": fields, "rulesets": ["period"] + (["gas_volume"] if kind == "gas" else [])}
        out.append((key, bp.validate_profile(bp.load_yaml(json.dumps(raw, ensure_ascii=False)), params, groups, rulesets)))
    return out


def documents(split: str) -> List[dict]:
    """The whole set as data. Splits share no document, number or seed; the split is by document, not by field."""
    rng, out = random.Random(SEEDS[split]), []
    for issuer, latin, bangla, kind, arrangement in ISSUERS:
        for language in LANGUAGES:
            for quality in QUALITIES:
                month, year = rng.randint(1, 12), 2025 if split == "development" else 2026
                last = 28 if month == 2 else 30 if month in (4, 6, 9, 11) else 31
                quantity = rng.randint(1_000, 950_000)
                factor = rng.choice(("1.000", "1.052", "0.987")) if kind == "gas" else None
                billed = int((Decimal(quantity) * Decimal(factor)).to_integral_value()) if factor else quantity
                value = {"account.number": f"{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}", "bill.number": f"{issuer[10:12].upper()}{year}{month:02d}{rng.randint(100, 999)}",
                         "period.start": f"{year}-{month:02d}-01", "period.end": f"{year}-{month:02d}-{last:02d}", "meter.serial": f"M{rng.randint(100000, 999999)}",
                         "meter.multiplier": str(rng.choice((1, 20, 40, 60))), "demand.kw.max": str(rng.randint(40, 990)), "energy.kwh.total": str(quantity),
                         "gas.volume.measured": str(quantity), "gas.volume.correction_factor": factor, "gas.volume.corrected": str(billed),
                         "cost.total": str(billed * rng.randint(9, 14))}
                chance = rng.random()
                state = "covered" if chance < 0.10 else "absent" if chance < 0.18 else "printed"
                out.append({"id": f"{split[:3]}-{issuer[10:]}-{language}-{quality}", "issuer": issuer, "header": latin if language == "en" else bangla,
                            "kind": kind, "arrangement": arrangement, "language": language, "quality": quality, "seed": rng.randrange(1 << 30),
                            "consumption_state": state, "values": {k: value[k] for k in _keys(kind)}})
    return out


def manifest(docs: List[dict]) -> str:
    return hashlib.sha256(json.dumps(docs, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _printed(key: str, value: str, language: str) -> str:
    if key in ("period.start", "period.end"):
        y, m, d = value.split("-")
        value = f"{d}/{m}/{y}"
    elif key in UNITS:
        value = f"{int(value):,}" if language == "en" else format_indian_comma(int(value))
    codes = key in ("account.number", "bill.number", "meter.serial")
    return to_bn_digits(value) if language == "bn" and not codes else value


def render(doc: dict):
    """The page as a picture, and the words printed on it (without the covered value)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    import numpy as np
    rng = random.Random(doc["seed"])
    w, h, words = 2480, 1900, []
    page = Image.new("L", (w, h), 255)
    draw = ImageDraw.Draw(page)
    # The bundled Bangla font has no Latin letters or punctuation; Pillow brings a Latin font of its own.
    big, text, small = ((ImageFont.truetype(str(FONT), size), ImageFont.load_default(size)) for size in (64, 44, 32))

    def write(x, y, words_, fonts):
        """Runs of Bangla and of everything else on one baseline; returns where the text ends."""
        base = y + fonts[1].size
        for run in re.findall(r"[\u0980-\u09FF]+|[^\u0980-\u09FF]+", words_):
            font = fonts[0] if "\u0980" <= run[0] <= "\u09FF" else fonts[1]
            draw.text((x, base), run, fill=25, font=font, anchor="ls")
            x += draw.textlength(run, font=font)
        return x

    def put(x, y, words_, fonts):
        words.extend(words_.split())
        return write(x, y, words_, fonts)

    put(160, 110, doc["header"], big)
    draw.line((160, 215, w - 160, 215), fill=30, width=5)
    put(160, 235, "SYNTHETIC TEST PAGE. NOT A REAL BILL.", small)
    rows, columns = list(doc["values"].items()), 2 if doc["arrangement"] == "two_columns" else 1
    width, y0, step = (w - 320) // columns, 360, 118
    for i, (key, value) in enumerate(rows):
        x, y = 160 + (i % columns) * width, y0 + (i // columns) * step
        consumption = key == CONSUMPTION[doc["kind"]]
        if consumption and doc["consumption_state"] == "absent":
            continue
        label = LABELS[key][0 if doc["language"] == "en" else 1]
        if doc["arrangement"] == "boxed":
            draw.rectangle((x, y - 18, x + width, y + step - 18), outline=60, width=3)
            draw.line((x + width * 0.45, y - 18, x + width * 0.45, y + step - 18), fill=60, width=3)
        put(x + 24, y, label, text)
        at = x + int(width * (0.48 if columns == 1 else 0.44))
        unit = UNITS.get(key)
        shown = _printed(key, value, doc["language"]) + (f" {unit}" if unit else "")
        if consumption and doc["consumption_state"] == "covered":
            end = write(at, y, shown, text)
            draw.rectangle((at - 10, y - 4, end + 10, y + 64), fill=70)
        else:
            put(at, y, shown, text)
    quality = doc["quality"]
    noise = lambda image, sigma: Image.fromarray(np.clip(np.asarray(image, dtype=np.float32) + np.random.default_rng(doc["seed"]).normal(
        0, sigma, (image.height, image.width)), 0, 255).astype("uint8"))
    scaled = lambda f: page.resize((int(w * f), int(h * f)), Image.LANCZOS)
    if quality == "scan_200_noise":
        page = noise(scaled(200 / 300).filter(ImageFilter.GaussianBlur(0.6)), 14)
    elif quality == "fax_150":
        page = noise(scaled(0.5), 10).point(lambda v: 255 if v > 150 else 0)
    elif quality == "low_100":
        page = scaled(1 / 3)
    elif quality == "skew_3":
        page = noise(page.rotate(rng.choice((-3, 3)) * rng.uniform(0.7, 1.0), expand=True, fillcolor=255, resample=Image.BICUBIC), 6)
    elif quality == "turned_90":
        page = page.rotate(rng.choice((90, 270)), expand=True)
    elif quality == "phone_photo":
        shift = [rng.uniform(0, 0.03) for _ in range(4)]
        page = page.transform((w, h), Image.QUAD, (-w * shift[0], -h * shift[1], -w * shift[2], h * (1 + shift[1]), w * (1 + shift[0]), h * (1 + shift[3]),
                                                   w * (1 + shift[2]), -h * shift[3]), resample=Image.BICUBIC, fillcolor=255).resize((int(w * 0.75), int(h * 0.75)))
        light = np.linspace(0.62, 1.0, page.width, dtype=np.float32)[None, :]
        page = noise(Image.fromarray((np.asarray(page, dtype=np.float32) * light).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8)), 7)
    data = io.BytesIO()
    page.save(data, "JPEG", quality=55) if quality == "phone_photo" else page.save(data, "PNG", dpi=(300, 300))
    return data.getvalue(), words


def _distance(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (x != y))
    return row[-1]


def _same(key: str, printed: str, got) -> bool:
    if key in ("period.start", "period.end"):
        return str(got) == printed
    if key in ("account.number", "bill.number", "meter.serial"):
        return str(got) == printed
    return got is not None and Decimal(str(got)) == Decimal(printed)


def judge(doc: dict, read: bx.Document, layouts: List[Tuple[str, dict]], by_id: Dict[str, dict]) -> dict:
    """What the system would show for this document, field by field."""
    status, hits = bx.detect(read, layouts)
    matched = status == "MATCHED" and hits == [doc["issuer"]]
    rows = bx.extract(read, by_id[hits[0]]) if status == "MATCHED" else []
    _, findings = bx.evaluate_bill([r for r in rows if r.status != "unmapped"], by_id[hits[0]]) if status == "MATCHED" else ([], [])
    blocked = {f["rule"] for f in findings if f["blocking"]}
    fields = []
    for key, printed in doc["values"].items():
        legible = key != CONSUMPTION[doc["kind"]] or doc["consumption_state"] == "printed"
        found = [r for r in rows if r.key == key]
        value = found[0].value if len(found) == 1 else None
        proposed = value is not None
        confidence = found[0].confidence if proposed else None
        accepted = proposed and key not in blocked and (confidence is None or confidence >= get_field_confidence_threshold(key))
        fields.append({"key": key, "legible": legible, "proposed": proposed, "accepted": accepted,
                       "correct": bool(proposed and legible and _same(key, printed, value) and (key not in UNITS or found[0].unit == UNITS[key])),
                       "confidence": confidence, "printed": printed, "read": None if value is None else str(value)})
    return {"layout": "matched" if matched else "wrong_layout" if status == "MATCHED" else status.lower(), "fields": fields}


def _one(doc: dict) -> dict:
    from . import document_reader
    picture, printed_words = render(doc)
    layouts = profiles()
    started = time.perf_counter()
    try:
        read = document_reader.read(picture, False, 20)
        failure = None
    except Exception as e:  # counted, never left out
        read, failure = bx.Document((bx.Page(1, (), 0, "not_read"),), "ocr"), getattr(e, "code", type(e).__name__)
    seconds = time.perf_counter() - started
    seen = [w.text for p in read.pages for w in p.words]
    errors = sum(min((_distance(word, s) for s in seen), default=len(word)) if word not in seen else 0 for word in printed_words)
    return {**{k: doc[k] for k in ("id", "issuer", "language", "quality", "consumption_state", "kind")}, **judge(doc, read, layouts, dict(layouts)),
            "failure": failure, "seconds": round(seconds, 3), "character_errors": min(errors, sum(map(len, printed_words))),
            "characters": sum(map(len, printed_words))}


def rate(k: int, n: int) -> dict:
    from .rag_confirmatory_eval import wilson
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "ci95": wilson(k, n) if n else None}


def summary(rows: List[dict]) -> dict:
    fields = [f for r in rows for f in r["fields"]]
    of = lambda keep: [f for f in fields if keep(f)]
    consumption = [f for r in rows for f in r["fields"] if f["key"] == CONSUMPTION[r["kind"]]]
    legible, accepted = of(lambda f: f["legible"]), of(lambda f: f["accepted"])
    good = lambda fs: sum(f["correct"] for f in fs)
    taken = [f for f in consumption if f["accepted"]]
    blank = [f for f in consumption if not f["legible"]]
    return {
        "documents": len(rows), "layout_recognised": rate(sum(r["layout"] == "matched" for r in rows), len(rows)),
        "wrong_layout": rate(sum(r["layout"] == "wrong_layout" for r in rows), len(rows)),
        "consumption_and_unit_correct_when_accepted": rate(good(taken), len(taken)),
        "consumption_accepted_of_legible": rate(sum(f["accepted"] for f in consumption if f["legible"]), sum(f["legible"] for f in consumption)),
        "wrong_but_accepted_fields": rate(len(accepted) - good(accepted), len(accepted)),
        "critical_wrong_but_accepted": rate(sum(f["key"] in CRITICAL and not f["correct"] for f in accepted), sum(f["key"] in CRITICAL for f in accepted)),
        "invented_where_nothing_is_legible": rate(sum(f["accepted"] for f in blank), len(blank)),
        "field_precision": rate(good(of(lambda f: f["proposed"])), len(of(lambda f: f["proposed"]))),
        "field_recall": rate(good(legible), len(legible)),
        "sent_to_a_person": rate(len(legible) - sum(f["accepted"] for f in legible), len(legible)),
        "to_be_corrected_by_a_person": rate(len(legible) - good(legible), len(legible)),
        "character_error_rate": round(sum(r["character_errors"] for r in rows) / max(1, sum(r["characters"] for r in rows)), 4),
        "failed_to_read": rate(sum(r["failure"] is not None for r in rows), len(rows)),
        "seconds": {"median": round(statistics.median(r["seconds"] for r in rows), 2), "p95": round(sorted(r["seconds"] for r in rows)[int(0.95 * (len(rows) - 1))], 2)},
    }


def real_world(folder: Optional[Path]) -> dict:
    """Real bills are never part of the repository. The folder holds, for each document, the file and `<name>.json` with
    {"issuer", "language", "quality", "consent": {"reference", "date"}, "kind", "values", "labelled_by", "checked_by"}."""
    found = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))] if folder and folder.is_dir() else []
    usable = [d for d in found if (d.get("consent") or {}).get("reference") and d.get("labelled_by") and d.get("checked_by") not in (None, d.get("labelled_by"))]
    issuers = {d["issuer"] for d in usable}
    ready = len(usable) >= TARGET_REAL_DOCUMENTS and len(issuers) >= TARGET_REAL_ISSUERS
    return {"status": "READY_TO_EVALUATE" if ready else "NOT_EVALUATED", "documents_with_consent_and_two_labellers": len(usable), "issuers": len(issuers),
            "needed": {"documents": TARGET_REAL_DOCUMENTS, "issuers": TARGET_REAL_ISSUERS}}


def run(split: str, workers: int) -> dict:
    docs = documents(split)
    os.environ.setdefault("OMP_THREAD_LIMIT", "1")
    with ProcessPoolExecutor(workers) as pool:
        rows = list(pool.map(_one, docs))
    version = subprocess.run(["tesseract", "--version"], capture_output=True, text=True).stdout.splitlines()[:1]
    by = lambda key: {name: summary([r for r in rows if r[key] == name]) for name in sorted({r[key] for r in rows})}
    return {"version": VERSION, "split": split, "seed": SEEDS[split], "manifest_sha256": manifest(docs), "synthetic": True, "reader": version,
            "parallel_readers": workers, "overall": summary(rows), "by_issuer": by("issuer"), "by_language": by("language"), "by_quality": by("quality"), "per_document": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--split", choices=sorted(SEEDS))
    parser.add_argument("--real", type=Path)
    parser.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2) // 2)))
    parser.add_argument("--pages", type=Path, help="also write the drawn pages there")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = run(args.split, args.workers) if args.split else {}
    report["real_world"] = real_world(args.real)
    if args.pages and args.split:
        args.pages.mkdir(parents=True, exist_ok=True)
        for doc in documents(args.split):
            (args.pages / f"{doc['id']}.{'jpg' if doc['quality'] == 'phone_photo' else 'png'}").write_bytes(render(doc)[0])
    if args.out:
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"overall": report.get("overall"), "real_world": report["real_world"]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
