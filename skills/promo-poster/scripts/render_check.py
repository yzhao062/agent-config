#!/usr/bin/env python3
"""Render a poster page to PNG and check it against its copy file.

Usage:
  python render_check.py POSTER.html POSTER.png COPY.md
      [--size 1080x1350] [--scale 2] [--font "EB Garamond" ...]
      [--min-font 24] [--optional included|omitted] [--max-bytes 5000000]

COPY.md holds one line per text element, written as "[Label] text", under a
heading that contains "Required" or "Optional". Every required line must
appear on the page. For optional lines, pass the designer's reported choice:
--optional included requires each one exactly, and --optional omitted fails
if any of them is still on the page (compare the rest of the visible text
with the copy by eye). Without --optional, the check passes only when every
optional line is present. A nonblank line in those sections that is not
"[Label] text", or a "[Label] text" line outside those sections, fails the
check, so a typo cannot drop a line silently.

A line matches the page text with its word spaces kept: a space in the copy
matches any run of whitespace, a line break (never a space) may fall beside
a Chinese, Japanese or Korean character, and a line that begins or ends
with a Latin letter or digit must not run into a neighboring letter ("Cat"
does not match "Catalogue", "Open AI" does not match "OpenAI"). The page text
is the rendered innerText, so CSS text-transform changes it: set text in the
case the copy uses.

The check renders the page in headless Chromium through Playwright, waits
for document.fonts.ready, writes the screenshot, and prints one PASS or FAIL
line per check: each copy line, each requested web font, rendered text inside
the canvas, rendered text not cut off by its own box or a clipping ancestor,
and the smallest text size. The geometry checks measure the rectangles of
the text itself. Any failed check makes the script exit 1. Inspect the
visuals in the PNG at full size for cropping, and zoom into the logo and the
smallest text to check for collisions and unexpected fonts.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LINE_RE = re.compile(r"^\[([^\]]+)\]\s*(.+?)\s*$")
# Code point ranges: CJK symbols and punctuation, kana, CJK extension A, CJK
# unified ideographs, Hangul syllables, CJK compatibility ideographs, and
# halfwidth and fullwidth forms. Built from integers so no raw CJK character
# sits in the source.
_CJK_RANGES = [(0x3000, 0x30FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xAC00, 0xD7AF),
               (0xF900, 0xFAFF), (0xFF00, 0xFFEF)]
CJK = "".join(f"{chr(a)}-{chr(b)}" for a, b in _CJK_RANGES)
CJK_RE = re.compile(f"[{CJK}]")
LATIN = "A-Za-z0-9" + f"{chr(0xC0)}-{chr(0x24F)}"
LATIN_RE = re.compile(f"[{LATIN}]")


def parse_copy(text: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]], list[str]]:
    """Return (required, optional, problems) from a copy file.

    required and optional are lists of (label, line). problems lists each
    nonblank line inside a Required or Optional section that is not a
    "[Label] text" line, an HTML comment, or a heading, and each "[Label] text"
    line outside those sections (for example under a misspelled heading).
    """
    required: list[tuple[str, str]] = []
    optional: list[tuple[str, str]] = []
    problems: list[str] = []
    section = None
    in_comment = False
    for n, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if in_comment:
            in_comment = "-->" not in stripped
            continue
        if stripped.startswith("<!--"):
            in_comment = "-->" not in stripped
            continue
        if raw.startswith("#"):
            lower = raw.lower()
            section = required if "required" in lower else optional if "optional" in lower else None
            continue
        if not stripped:
            continue
        m = LINE_RE.match(stripped)
        if section is None:
            if m:
                problems.append(f"line {n} is a [Label] line outside a Required or Optional section: {stripped[:50]!r}")
            continue
        if m:
            section.append((m.group(1), m.group(2)))
        else:
            problems.append(f"line {n} is not '[Label] text': {stripped[:50]!r}")
    return required, optional, problems


def line_pattern(line: str) -> re.Pattern:
    """A regex that finds the copy line in page text, keeping word spaces."""
    chars = list(re.sub(r"\s+", " ", line.strip()))
    parts = []
    for i, ch in enumerate(chars):
        if ch == " ":
            parts.append(r"\s+")
            continue
        if parts and chars[i - 1] != " " and (CJK_RE.match(ch) or CJK_RE.match(chars[i - 1])):
            parts.append(r"(?:\r?\n)*")
        parts.append(re.escape(ch))
    pattern = "".join(parts)
    if chars and LATIN_RE.match(chars[0]):
        pattern = f"(?<![{LATIN}])" + pattern
    if chars and LATIN_RE.match(chars[-1]):
        pattern += f"(?![{LATIN}])"
    return re.compile(pattern)


def present(line: str, page: str) -> bool:
    return line_pattern(line).search(page) is not None


def optional_state(optional: list[tuple[str, str]], page: str, choice: str | None) -> tuple[bool, str]:
    """(ok, description) for the optional lines, given the designer's reported choice."""
    matches = [(label, present(line, page)) for label, line in optional]
    found = [label for label, matched in matches if matched]
    missing = [label for label, matched in matches if not matched]
    if choice == "included":
        return (not missing, "included" + (f"; missing or altered: {', '.join(missing)}" if missing else ""))
    if choice == "omitted":
        return (not found, "omitted" + (f"; still on the page: {', '.join(found)}" if found else
                                        "; compare the rest of the visible text with the copy by eye"))
    if not missing:
        return True, "all present"
    return False, (f"not all present ({', '.join(missing)} missing or altered): "
                   "pass --optional included or --optional omitted as the designer reported")


PAGE_PROBE = """([w, h]) => {
  const all = [document.body, ...document.querySelectorAll('body *')];
  const outside = [], clipped = [];
  // With html at overflow visible, body's overflow moves to the viewport and body
  // itself clips nothing; the canvas check already covers the viewport.
  const rootStyle = getComputedStyle(document.documentElement);
  const bodyPropagates = rootStyle.overflowX === 'visible' && rootStyle.overflowY === 'visible';
  let smallest = null;
  for (const e of all) {
    const rects = [];
    for (const node of e.childNodes) {
      if (node.nodeType !== 3 || !node.textContent.trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      rects.push(...[...range.getClientRects()].filter(r => r.width > 0 && r.height > 0));
    }
    if (!rects.length) continue;
    const s = getComputedStyle(e);
    if (s.visibility !== 'visible') continue;
    const cls = typeof e.className === 'string' ? e.className.trim().split(/\\s+/).filter(Boolean)[0] || '' : '';
    const name = e.tagName.toLowerCase() + (cls ? '.' + cls : '');
    if (rects.some(r => r.left < -0.5 || r.top < -0.5 || r.right > w + 0.5 || r.bottom > h + 0.5)) outside.push(name);
    // Only boxes on the containing-block chain can clip. An absolutely positioned
    // box escapes static ancestors up to its nearest positioned or transformed one;
    // a fixed box escapes everything up to its nearest transformed ancestor, or to
    // the viewport when there is none.
    const transformed = p => { const ps = getComputedStyle(p);
      return ps.transform !== 'none' || ps.filter !== 'none' || ps.perspective !== 'none'; };
    const chain = [];
    for (let n = e; n && n !== document.documentElement; ) {
      chain.push(n);
      const pos = getComputedStyle(n).position;
      let p = n.parentElement;
      if (pos === 'absolute') {
        while (p && p !== document.documentElement && getComputedStyle(p).position === 'static' && !transformed(p)) p = p.parentElement;
      } else if (pos === 'fixed') {
        while (p && p !== document.documentElement && !transformed(p)) p = p.parentElement;
      }
      n = p;
    }
    for (const a of chain) {
      if (a instanceof SVGElement) continue;
      if (a === document.body && bodyPropagates) continue;
      const as = getComputedStyle(a);
      if (as.display === 'inline' || as.display === 'contents') continue;
      const clipX = /^(hidden|clip|auto|scroll)$/.test(as.overflowX);
      const clipY = /^(hidden|clip|auto|scroll)$/.test(as.overflowY);
      if (!clipX && !clipY) continue;
      // getBoundingClientRect() includes CSS transforms and clientWidth does not,
      // so scale the padding box into the same coordinates as the text rectangles.
      const box = a.getBoundingClientRect();
      const sx = a.offsetWidth ? box.width / a.offsetWidth : 1, sy = a.offsetHeight ? box.height / a.offsetHeight : 1;
      const left = box.left + a.clientLeft * sx, top = box.top + a.clientTop * sy;
      const right = left + a.clientWidth * sx, bottom = top + a.clientHeight * sy;
      if (rects.some(r =>
          (clipX && (r.left < left - 0.5 || r.right > right + 0.5)) ||
          (clipY && (r.top < top - 0.5 || r.bottom > bottom + 0.5)))) {
        clipped.push(name);
        break;
      }
    }
    const fs = parseFloat(s.fontSize);
    if (smallest === null || fs < smallest.size) smallest = {size: fs, el: name, text: e.textContent.trim().slice(0, 40)};
  }
  return {outside, clipped, smallest};
}"""

FONT_PROBE = """f => {
  const norm = s => s.trim().replace(/^(["'])(.*)\\1$/, '$2').toLowerCase();
  return [...document.fonts].some(x => norm(x.family) === norm(f) && x.status === 'loaded');
}"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("html", type=Path)
    ap.add_argument("png", type=Path)
    ap.add_argument("copy", type=Path)
    ap.add_argument("--size", default="1080x1350", help="CSS canvas, WIDTHxHEIGHT")
    ap.add_argument("--scale", type=float, default=2.0, help="device scale factor")
    ap.add_argument("--font", action="append", default=[],
                    help="a web font family declared with @font-face that must have loaded, repeatable "
                         "(installed system fonts are not in document.fonts; check those by eye)")
    ap.add_argument("--min-font", type=float, default=None, help="smallest allowed font size in CSS px")
    ap.add_argument("--optional", choices=["included", "omitted"], default=None,
                    help="the designer's reported choice for the optional lines")
    ap.add_argument("--max-bytes", type=int, default=None, help="largest allowed PNG size in bytes")
    args = ap.parse_args()

    w, h = (int(v) for v in args.size.lower().split("x"))
    required, optional, problems = parse_copy(args.copy.read_text(encoding="utf-8"))
    if not required:
        print(f"FAIL no [Label] lines under a Required heading in {args.copy}")
        return 1

    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=args.scale)
        page.goto(args.html.resolve().as_uri(), wait_until="networkidle")
        page.evaluate("document.fonts.ready.then(() => true)")
        # document.fonts.check() is true for a family with no FontFace at all, so
        # require a FontFace of that family whose status is "loaded".
        fonts = [(fam, page.evaluate(FONT_PROBE, fam)) for fam in args.font]
        text = page.inner_text("body")
        probe = page.evaluate(PAGE_PROBE, [w, h])
        page.screenshot(path=str(args.png))
        browser.close()

    failed = False

    def report(ok: bool, msg: str) -> None:
        nonlocal failed
        failed |= not ok
        print(("PASS " if ok else "FAIL ") + msg)

    for problem in problems:
        report(False, f"copy file: {problem}")
    for label, line in required:
        report(present(line, text), f"required: {label}")
    if optional:
        ok, state = optional_state(optional, text, args.optional)
        report(ok, f"optional lines: {state}")
    for fam, ok in fonts:
        report(ok, f"web font loaded: {fam}")
    report(not probe["outside"], f"text inside the {w}x{h} canvas" + (f": {probe['outside'][:5]}" if probe["outside"] else ""))
    report(not probe["clipped"], "no clipped text" + (f": {probe['clipped'][:5]}" if probe["clipped"] else ""))
    small = probe["smallest"]
    if small:
        msg = f"smallest text {small['size']:g}px ({small['el']}: {small['text']!r})"
        report(args.min_font is None or small["size"] >= args.min_font, msg)

    from PIL import Image

    with Image.open(args.png) as im:
        size = im.size
    nbytes = args.png.stat().st_size
    report(size == (round(w * args.scale), round(h * args.scale)), f"PNG {size[0]}x{size[1]}, {nbytes:,} bytes")
    if args.max_bytes is not None:
        report(nbytes <= args.max_bytes, f"PNG under {args.max_bytes:,} bytes")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
