#!/usr/bin/env python3
"""wallsplit: schneidet ein Bild für Wallpaper zu.

Triple-Modus (Dell + ROG PG279Q + Dell): ein breites Bild wird in drei Dateien
geteilt, Maße und Rahmenlücken der Monitore werden berücksichtigt.
Single-Modus: ein Ausschnitt in beliebiger Zielgröße.

Beispiele:
  python wallsplit.py panorama.jpg
  python wallsplit.py panorama.jpg --align bottom --zoom 1.3 --focus 0.4 0.5
  python wallsplit.py foto.jpg --mode single --size 1206x2622

Installation: pip install pillow
"""
import argparse
from pathlib import Path
from PIL import Image, ImageOps

# Monitore in cm (sichtbare Fläche): 23,8" / 27" / 23,8"
SIDE_W, SIDE_H = 52.7, 29.6
MID_W, MID_H = 59.8, 33.6
SIDE_PX, MID_PX = (1920, 1080), (2560, 1440)


def crop_box(img, ratio, zoom, focus):
    """Ausschnitt mit Seitenverhältnis ratio (w/h), zoom >= 1, focus = Mittelpunkt 0..1."""
    w, h = img.size
    cw = min(w, h * ratio)
    ch = cw / ratio
    cw, ch = cw / zoom, ch / zoom
    cx = min(max(focus[0] * w, cw / 2), w - cw / 2)
    cy = min(max(focus[1] * h, ch / 2), h - ch / 2)
    return cx - cw / 2, cy - ch / 2, cw, ch


def save(img, box, parts, out, stem):
    """parts: Liste (Name, x, y, w, h, Pixelgröße) im Koordinatensystem von box (Gesamtrahmen)."""
    bx, by, bw, bh, total_w, total_h = box
    k = bw / total_w  # Bildpixel pro cm
    for name, x, y, w, h, px in parts:
        region = (bx + x * k, by + y * k, bx + (x + w) * k, by + (y + h) * k)
        res = img.resize(px, Image.LANCZOS, box=region)
        suffix = f"-{name}" if name else ""
        path = out / f"{stem}{suffix}-{px[0]}x{px[1]}.png"
        res.save(path)
        scale = px[0] / (w * k)
        warn = "  (wird hochskaliert, evtl. unscharf)" if scale > 1.02 else ""
        print(f"{path}{warn}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--mode", choices=["triple", "single"], default="triple")
    ap.add_argument("--size", default="2560x1440", help="Zielgröße im Single-Modus, z. B. 1206x2622")
    ap.add_argument("--zoom", type=float, default=1.0, help="1 = größtmöglicher Ausschnitt, 2 = doppelt so nah")
    ap.add_argument("--focus", type=float, nargs=2, default=[0.5, 0.5], metavar=("X", "Y"),
                    help="Mittelpunkt des Ausschnitts, 0..1 (Standard 0.5 0.5)")
    ap.add_argument("--align", choices=["center", "bottom", "top"], default="center",
                    help="Triple: Lage der Seitenmonitore zum mittleren")
    ap.add_argument("--gap", type=float, default=1.0, help="Triple: Rahmenlücke in cm (Standard 1)")
    ap.add_argument("--out", default=".", help="Ausgabeordner")
    a = ap.parse_args()

    src = Path(a.image)
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"Original: {img.width}x{img.height}")

    if a.mode == "triple":
        total_w = 2 * SIDE_W + MID_W + 2 * a.gap
        total_h = MID_H
        off = {"center": 0.5, "bottom": 1.0, "top": 0.0}[a.align] * (MID_H - SIDE_H)
        parts = [
            ("links", 0, off, SIDE_W, SIDE_H, SIDE_PX),
            ("mitte", SIDE_W + a.gap, 0, MID_W, MID_H, MID_PX),
            ("rechts", SIDE_W + MID_W + 2 * a.gap, off, SIDE_W, SIDE_H, SIDE_PX),
        ]
    else:
        w, h = (int(v) for v in a.size.lower().split("x"))
        total_w, total_h = w, h
        parts = [("", 0, 0, w, h, (w, h))]

    x, y, bw, bh = crop_box(img, total_w / total_h, a.zoom, a.focus)
    save(img, (x, y, bw, bh, total_w, total_h), parts, out, src.stem)


if __name__ == "__main__":
    main()
