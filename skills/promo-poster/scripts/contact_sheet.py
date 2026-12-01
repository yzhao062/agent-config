#!/usr/bin/env python3
"""Lay several poster PNGs side by side on one labeled contact sheet.

Usage:
  python contact_sheet.py OUT.png A.png B.png ... [--labels a,b,...] [--cols 3] [--width 720]

Each image is scaled to --width pixels wide, keeping its aspect ratio, under a
numbered label (the file's parent folder name, or its own name when it sits
in the current folder, unless --labels is given). A
missing file leaves a labeled gap and a line on stdout, so one failed draft
does not hide the others. The script exits 1 when every image is missing.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def load_font(size: int):
    for name in ("Helvetica.ttc", "Arial.ttf", "DejaVuSans.ttf"):
        for base in ("/System/Library/Fonts", "/Library/Fonts", "/usr/share/fonts/truetype/dejavu", "C:/Windows/Fonts"):
            path = Path(base) / name
            if path.exists():
                return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("images", type=Path, nargs="+")
    ap.add_argument("--labels", default=None, help="comma-separated labels, one per image")
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--width", type=int, default=720, help="width of each tile in pixels")
    args = ap.parse_args()
    if args.cols < 1 or args.width < 1:
        ap.error("--cols and --width must be positive")

    labels = args.labels.split(",") if args.labels else [p.parent.name or p.stem for p in args.images]
    if len(labels) != len(args.images):
        print("FAIL --labels must name every image", file=sys.stderr)
        return 2

    tiles = []
    for path in args.images:
        if path.exists():
            im = Image.open(path).convert("RGB")
            tiles.append(im.resize((args.width, round(im.height * args.width / im.width)), Image.LANCZOS))
        else:
            print(f"missing {path}")
            tiles.append(None)
    tile_h = max((t.height for t in tiles if t is not None), default=args.width)

    pad, lab = 24, 44
    cols = min(args.cols, len(tiles))
    rows = -(-len(tiles) // cols)
    sheet = Image.new("RGB", (cols * (args.width + pad) + pad, rows * (tile_h + lab + pad) + pad), "white")
    draw = ImageDraw.Draw(sheet)
    font = load_font(28)
    for i, (tile, label) in enumerate(zip(tiles, labels)):
        x = pad + (i % cols) * (args.width + pad)
        y = pad + (i // cols) * (tile_h + lab + pad)
        draw.text((x, y + 6), f"{i + 1}. {label}", fill="black", font=font)
        if tile is None:
            draw.text((x, y + lab + 20), "missing", fill="red", font=font)
        else:
            sheet.paste(tile, (x, y + lab))
    sheet.save(args.out)
    print(args.out)
    if all(t is None for t in tiles):
        print("FAIL every image is missing; the sheet has no draft to pick", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
