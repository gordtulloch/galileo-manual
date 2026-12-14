#!/usr/bin/env python3
"""Wraparound cover PDF: rear | spine | front on one 17.574 x 11.25 in page (0.574 in spine, 0.125 in bleed top/bottom).
The spine and bleed are blended from the covers' own edge pixels (no text on the spine)."""
import io
from pathlib import Path

import numpy as np
from PIL import Image
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

ROOT = Path(__file__).parent
DPI = 192                      # the cover art is 1632 x 2112 px = 8.5 x 11 in at 192 dpi
W_IN, H_IN, SPINE_IN, BLEED_IN = 17.574, 11.25, 0.574, 0.125
rear = np.asarray(Image.open(ROOT / "Rear cover (Letter)@2x (2).png").convert("RGB"), dtype=float)
front = np.asarray(Image.open(ROOT / "Front cover (Letter)@2x.png").convert("RGB"), dtype=float)

bleed, spine = round(BLEED_IN * DPI), round(SPINE_IN * DPI)
h, w = rear.shape[:2]
t = np.linspace(0, 1, spine)[None, :, None]
spine_px = rear[:, -1:, :] * (1 - t) + front[:, :1, :] * t          # per-row blend of the two facing edges
row = np.concatenate([rear, spine_px, front], axis=1)
row = np.concatenate([np.repeat(row[:1], bleed, 0), row, np.repeat(row[-1:], bleed, 0)], axis=0)
buf = io.BytesIO()
Image.fromarray(row.clip(0, 255).astype("uint8")).save(buf, "PNG")
buf.seek(0)

out = ROOT / "build" / "Galileo-Cover-Spread.pdf"
out.parent.mkdir(exist_ok=True)
c = canvas.Canvas(str(out), pagesize=(W_IN * inch, H_IN * inch))
from reportlab.lib.utils import ImageReader
c.drawImage(ImageReader(buf), 0, 0, W_IN * inch, H_IN * inch)
c.showPage(); c.save()
print(f"Wrote {out}  ({row.shape[1]} x {row.shape[0]} px)")
