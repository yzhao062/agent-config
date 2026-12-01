# Unit {UNIT_ID}: quick first-draft poster for {PROJECT}, built around {VISUAL_SHORT}

<!--
Template for one first-draft unit. Fill every {PLACEHOLDER}. Give each unit a
different {VISUAL}, its approved copy.md (with this draft's caption line, if
any), and the site's top.png, logo.png and style.json in its working
directory before dispatch. Delete this comment.
-->

## Context

{CONTEXT: two or three sentences on what the project is, who the poster is for, and where it will be posted.} Several designers each make one starting version so the author can pick a direction. Aim to finish in about ten minutes: one render, one look, fix what is visibly wrong, done.

Your working directory contains `copy.md` (the poster text, final), `top.png` (the project website, for its look), `logo.png` (the site's logo), and `style.json` (the site's fonts, colors, and logo markup).

## The Visual Carries the Poster

Build the poster around one large visual: **{VISUAL}**. It takes roughly half the canvas or more, or runs as a faint full-bleed background behind the text, whichever composes better.

- Generate it with code from its definition: inline JavaScript drawing to canvas or SVG in the HTML, or a Python script that writes an SVG or PNG you embed. Do not draw it by hand or approximate it with decorative shapes.
- No labels, formulas, numbers, or invented content (sample problems, quotes, statistics) inside it.
- Palette from the website: {PALETTE}. Tints and shades of these are fine.

## Text Rules

- Print every line under Required Text in `copy.md` exactly, character for character. The bracketed labels are not printed. Line breaks and arrangement are yours; do not change a line's case with CSS `text-transform`.
- Lines under Optional Text are your choice, all of them or none.
- Add no other words, numbers, or claims.
- Use the site's logo as it appears in `logo.png`; add no logo of any other organization.
- Headline at least {HEADLINE_MIN} CSS px; nothing below {TEXT_MIN} CSS px.

## Output

- Lay out at {WIDTH} x {HEIGHT} CSS px and render at device scale factor {SCALE} to `poster.png`, from a single `poster.html`.
- Render with {PYTHON} and Playwright (Chromium is installed); wait for `document.fonts.ready`. Do not install anything. Fonts: {FONTS}.
- Quick check: the PNG size; each required line in `document.body.innerText` with its word spaces kept (a line break may fall between Chinese characters); no text outside the canvas or cut off by a box with hidden overflow. Then look at the PNG once and fix any overlap, cut-off text, or badly cropped visual.
- Work only in the current directory. Never run git.

## Final Message

```
# {UNIT_ID} result
Conclusion: <one line>
Files: <absolute paths of poster.html, poster.png, and any generator script>
Open items: <or "none">
Verification: <the quick check result, and how you made sure the visual is drawn correctly: the construction you used and one numeric check of it>

<two sentences on the design, and whether you used the optional lines>
```
