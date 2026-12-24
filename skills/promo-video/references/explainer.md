# Narrated Explainers

Read this when the video explains an idea (a paper, a method, a line of work) in two to three minutes of narration rather than demonstrating a package's output, for example an entry to an educational video call. The pipeline is the same; the scenes are `custom` scenes timed from the narration, and the rules below come from the first such video.

## Shape

- **Title card first.** About four seconds, music only: the title, a one-line subtitle that says what the viewer will learn, the makers' affiliation, and an institution logo when wanted. It tells viewers what to expect before the story starts; a cold open before the title is the alternative.
- **One running example.** Carry one concrete case through every scene. Mark what is invented in words ("Picture this", "suppose") rather than with badges on the frames.
- **Limits before the wider view.** A sentence that bounds the methods just shown (what each assumes or leaves open) comes right after them, before any scene that widens to related work or a project family, so "these methods" keeps its meaning.
- **A family or related-work grid** shows each entry's name and the source page's own type label. Descriptions and numbers add claims that need checking; leave them to the linked page.
- **End card.** Title, affiliation, paper link, project page, music and narration credits, photo credits, logo.

## Timing From the Script

1. Write `SCRIPT.json` as scenes with `lead`, `tail` and `lines` (see the docstring of `scripts/plan_timing.py`). Keep its scene names and order identical to the scene list in `video.js`, and its `fade` equal to `VIDEO.fade`, or the subtitles drift from the picture. A line can be `{"say": "S Q L ...", "text": "SQL ..."}` when the voice needs a spelling the captions should not show.
2. Run `python scripts/plan_timing.py SCRIPT.json OUT`. It writes `narration.json` for `narrate.py`, `site/timing.js` (it defines `window.TIMING`) and `subtitles.srt`, and prints each scene's start and length.
3. Add `<script src="timing.js"></script>` before `<script src="video.js"></script>` in `index.html`. Custom scenes read the table through two helpers the scene code defines, `const at = (n, i) => TIMING[n].lines[i].o` (a sentence's offset in its scene) and `const len = (n, i) => TIMING[n].lines[i].l` (its length), and return `TIMING[n].dur` from `build`, so every cue follows the measured voice. Run the script again after any change to a line; never hand-edit offsets.
4. `narrate.py` synthesizes every line again rather than reusing the measured takes, so pass both scripts the same `--voice` and `--rate`, and read the gaps `narrate.py` prints: it stops unless each line ends at least `--min-gap` (0.25 s by default) before the next line starts, and the last line that long before the video ends.

**Pace.** In the first explainer, edge-tts at `+5%` spoke about 3.7 words per second within its sentences. Budget a recorded voice at about 2.5 words per second, an assumption for a careful human read: it runs near `words / 2.5 + non-speech seconds`, the estimate `plan_timing.py` prints. With about 50 s of title, leads, pauses and tails, a three-minute cap then leaves room for about 320 words. Check this before promising that a recorded voice will fit.

## Real Photographs

Use a photograph where the narration names a physical object (a document, a server room, a seal), where the viewer needs a sense of place, or where the canvas is empty; the first explainer used seven, after its author found the diagram-only cut too artificial. Give them one treatment, either a rounded card with the panels' border and shadow, or a full-frame background blurred and washed white. Each zooms slowly, set from the scene's time alone.

- **License.** Prefer public domain, CC0, the Pexels License and the Unsplash License (not Unsplash+), which need no attribution. Reject SA, NC, ND, editorial-only and paid stock. CC BY 4.0 asks the user to credit the creator and anyone else the licensor names, keep any supplied copyright and warranty notices, give the source link where reasonably practicable, name the license with its link, and note any changes while keeping earlier change notices; a credits page linked from the end card can carry this, but credits on screen keep a downloaded file compliant on its own. Take another photo when one exists.
- **Content.** No visible brand (laptop lids are the usual offender), no readable personal data, no identifiable face, no recognizable building or news event, and nothing that could pass for the real case the video describes.
- **Verify every pick yourself.** Read each license on its source page. The Wikimedia Commons API returns license metadata (`prop=imageinfo&iiprop=extmetadata`; send a descriptive `User-Agent`), and the file page shows whether an upload carries a permission record. Stock sites may refuse plain command-line fetches (Pexels returned 403), so read such pages with a browser-like fetch tool. Open every pick at full size: a search worker's "no identifiable faces" was once wrong.
- **Record.** Keep the cropped files in the site and a credits table (placement, source page, author, license) in the project's records, and credit every author on the end card even when the license does not ask for it.
- **Parallel search.** Follow `prun` for authorization and routing. Give each worker a shot or two, the requirements above, generic search terms and a separate disposable output directory. For headless workers set `PRUN_SCRATCH_CWD` to that directory. Pass `--mode accept-edits` for Agy, Claude and Grok. Omit the flag for Codex. Request a few candidates per shot with source page, author, quoted license wording and a contact sheet. Check the files in each directory. An Agy unit that times out after recording its conversation can resume with `--continue-from <state-dir>` and a fresh `--result-file`.

## Logos

Use the institution's own logo file (from its brand kit or the makers' slide template), trimmed and scaled, never redrawn, and place it as an `<img>` (a file in the site or a data URI). The template waits for every `<img>` that `build` inserted, but not for a CSS background, and it reports ready even when an image fails to load, so look for the logo in the stills. Leave seals and third-party marks off unless the user asks for them.

## Review and Versions

- With a reviewer that reads a snapshot of the git index (as `/vet` does), stage the intended versions of the contact sheet, the photos and the site before the round; untracked stills and the mp4 are invisible to it.
- When the user lifts an earlier exclusion (names that were off limits), rewrite the reviewer's disclosure focus before the round, or it blocks on content that is now intended.
- Render each new cut to a new file name and keep the last reviewed cut as the fallback. For an edit to the picture only, compare `timeline.json` before and after; when it is unchanged, render the picture and mix it with the existing voice and music. Synthesize any voice or music track whose inputs changed (a line's text, a spelling, the voice, the rate, the music's duration or groove).
- `music.py` aligns the groove window to its bar grid; read the window it prints rather than the one requested.
