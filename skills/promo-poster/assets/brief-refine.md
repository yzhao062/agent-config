# Unit {UNIT_ID}: refine the chosen poster

<!--
Template for the follow-up turn on the draft the author picked. Send it to the
same unit in its original working directory (PRUN_SCRATCH_CWD, which still
holds its files). Agy and Grok also pass --continue-from its state directory;
Headless Codex and Claude take fresh turns. List only the author's changes. Delete this comment.
-->

The author picked your `{PICKED_FILE}` as the direction. Make a refined version with the changes below and change nothing else: same layout idea, same visual and its code, same palette.

## Changes

{CHANGES: one numbered item per request from the author, in their terms, with any measurable target. Examples from the first poster:
1. Text slightly larger: scale every font size by about 1.1, and rebalance the spacing so nothing collides.
2. Keep the quotation and use the updated copy.md (curly quotation marks).
3. Add the website's logo, matched to logo.png: name the glyphs, fonts, weights, colors, and spacing read from style.json, and where any web font loads from.}

## Rules (Unchanged)

- Every Required Text line in `copy.md` verbatim, labels not printed; optional lines all or none; no other words, numbers, or logos.
- Canvas {WIDTH} x {HEIGHT} CSS px at device scale factor {SCALE}, rendered with {PYTHON} and Playwright after `document.fonts.ready`. No installs.
- Do not modify or delete the earlier files. Never run git.

## Output and Check

Write `{OUT_STEM}.html` and `{OUT_STEM}.png`. Check the PNG size; each required line in `document.body.innerText` with its word spaces kept; no text outside the canvas or cut off by a box with hidden overflow; and which requested web fonts loaded. Look at the PNG, and compare the logo glyphs against `logo.png` side by side before you finish.

## Final Message

```
# {UNIT_ID} result
Conclusion: <one line>
Files: <absolute paths of {OUT_STEM}.html and {OUT_STEM}.png>
Open items: <or "none">
Verification: <check results, font sizes before and after, and which requested web fonts loaded>

<two sentences on what changed, and whether the final poster includes or omits the optional lines>
```
