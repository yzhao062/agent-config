#!/usr/bin/env python3
"""Read a project's website the way a browser shows it: text, look, and logo.

Usage:
  python site_probe.py URL OUTDIR [--page /terms --page /credit ...]

Many project sites are single-page apps, so curl returns an empty shell.
This script renders each page in headless Chromium through Playwright and
writes to OUTDIR:

  index.txt         the rendered text of the home page
  NN-<page>.txt     the rendered text of each --page, numbered in the order
                    given, for checking poster facts
  top.png           the top 1800 px of the home page, the visual reference
  style.json        computed body and h1 font and colors, the first
                    emphasized headline color, the logo candidate's markup and
                    text styles, and icon links
  logo.png          a 3x screenshot of the logo candidate: the first visible
                    link in the page's header or nav

The logo candidate is a guess. Confirm it against the logo the author wants
before handing logo.png to a designer; the script prints which element it
took, or says that it found none. Copy the palette and fonts from style.json
into the brief, and read each .txt before writing a fact on the poster.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

PROBE = """() => {
  const pick = sel => { const e = document.querySelector(sel); if (!e) return null;
    const s = getComputedStyle(e);
    return {font: s.fontFamily, weight: s.fontWeight, color: s.color, background: s.backgroundColor}; };
  const em = document.querySelector('h1 em, h1 i');
  const visible = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return s.visibility !== 'hidden' && s.display !== 'none' && r.width > 1 && r.height > 1 &&
    r.right > 0 && r.bottom > 0 && r.left < innerWidth && r.top < innerHeight; };
  const a = [...document.querySelectorAll('header a, nav a')].find(visible) || null;
  const logoHTML = a ? a.outerHTML : null;
  if (a) a.setAttribute('data-site-probe-logo', '1');
  const leaves = a ? [...a.querySelectorAll('*')].filter(e => e.children.length === 0 && e.textContent.trim()) : [];
  const nodes = leaves.length ? leaves : (a && a.textContent.trim() ? [a] : []);
  const parts = nodes.map(e => {
    const s = getComputedStyle(e);
    return {text: e.textContent.trim(), font: s.fontFamily, size: s.fontSize, weight: s.fontWeight,
            style: s.fontStyle, color: s.color, letterSpacing: s.letterSpacing,
            marginRight: s.marginRight, inlineStyle: e.getAttribute('style')}; });
  return {
    body: pick('body'), h1: pick('h1'),
    h1Emphasis: em ? getComputedStyle(em).color : null,
    logoHTML,
    logoParts: parts,
    icons: [...document.querySelectorAll('link[rel*=icon]')].map(l => l.href),
    stylesheets: [...document.querySelectorAll('link[rel=stylesheet]')].map(l => l.href),
  };
}"""


def slug(path: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", path).strip("-") or "index"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url")
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--page", action="append", default=[], help="another path to read, repeatable")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

    args.outdir.mkdir(parents=True, exist_ok=True)
    logo_png = args.outdir / "logo.png"
    logo_png.unlink(missing_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=3)
        page.goto(args.url, wait_until="networkidle")
        page.wait_for_timeout(1000)
        (args.outdir / "index.txt").write_text(page.inner_text("body"), encoding="utf-8")
        style = page.evaluate(PROBE)
        (args.outdir / "style.json").write_text(json.dumps(style, indent=2, ensure_ascii=False), encoding="utf-8")
        logo = page.query_selector("[data-site-probe-logo]")
        if logo:
            logo.screenshot(path=str(logo_png), timeout=10000)
            print(f"logo candidate: {style['logoHTML'][:120]}")
        else:
            print("no visible link in a header or nav; no logo.png written")
        shot = browser.new_page(viewport={"width": 1280, "height": 1800})
        shot.goto(args.url, wait_until="networkidle")
        shot.wait_for_timeout(1000)
        shot.screenshot(path=str(args.outdir / "top.png"))
        for i, path in enumerate(args.page, start=1):
            page.goto(urljoin(args.url, path), wait_until="networkidle")
            page.wait_for_timeout(1000)
            (args.outdir / f"{i:02d}-{slug(path)}.txt").write_text(page.inner_text("body"), encoding="utf-8")
        browser.close()

    for f in sorted(args.outdir.iterdir()):
        print(f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
