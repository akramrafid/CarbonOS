"""Makes the scan of the live demonstration bill: the same fictional page as pixels, slightly turned, with scanner noise.
Run only when the bill changes, then pin it:  .venv/bin/python scripts/demo/build_scan.py && scripts/demo/pin.sh"""
import json
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageFilter

FIXTURE = Path(__file__).resolve().parents[2] / "inference/esg_rag/demo_fixture"
DPI = 150
name = next(b["file"] for b in json.loads((FIXTURE / "fixture.json").read_text(encoding="utf-8"))["bills"] if b.get("upload_live"))
source = FIXTURE / "bills" / name
page = pdfium.PdfDocument(source.read_bytes())[0].render(scale=DPI / 72).to_pil().convert("L")
page = page.rotate(0.8, fillcolor=250, resample=Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.5))
noise = np.random.default_rng(4).normal(0, 5, (page.height, page.width))
Image.fromarray(np.clip(np.asarray(page, dtype=float) * 0.97 + noise, 0, 255).astype("uint8")).save(
    source.with_name(source.stem + "-scan.jpg"), "JPEG", quality=70, dpi=(DPI, DPI))
