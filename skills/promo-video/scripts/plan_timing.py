"""Time a narrated video from its script: measure each sentence with edge-tts, then derive scene lengths,
sentence offsets, narration lines, and subtitles.

    python plan_timing.py SCRIPT.json OUTDIR [--voice en-US-GuyNeural] [--rate +5%]

SCRIPT.json holds {"fade": 0.45, "gap": 0.6, "scenes": [{"name", "lead", "tail", "lines"}]}, where fade is the
template's crossfade, gap the pause between sentences, lead the time before a scene's first sentence, and tail
the time after its last. A line is a string, or {"say": ..., "text": ...} when the voice needs a spelling (such
as "S Q L" for an acronym) that the captions should not show. A scene with no lines (a silent title card) lasts
lead + tail.

Writes OUTDIR/narration.json (lines for narrate.py), OUTDIR/site/timing.js (window.TIMING, read by custom scenes),
and OUTDIR/subtitles.srt (one cue per sentence, on the timeline the template builds with its crossfade). Each
sentence is synthesized once and cached by voice, rate, and spoken text in OUTDIR/tts-cache.
"""
import argparse
import hashlib
import json
import os
import subprocess

SR = 44100


def plan(spec, measure):
    """Lay out the scenes. measure(say) returns a sentence's spoken length in seconds.

    Returns (timing, narration, cues, total): timing maps a scene name to {dur, start, lines: [{o, l, text}]},
    narration lists {scene, offset, text} for narrate.py, cues lists (start, end, text) on the video's clock.
    """
    fade, gap = spec["fade"], spec["gap"]
    names = [sc["name"] for sc in spec["scenes"]]
    repeated = sorted({n for n in names if names.count(n) > 1})
    if repeated:  # the timing table, the template and narrate.py all look scenes up by name
        raise ValueError(f"scene names must be unique; repeated: {', '.join(repeated)}")
    timing, narration, cues = {}, [], []
    start = 0.0
    scenes = spec["scenes"]
    for i, sc in enumerate(scenes):
        t = sc["lead"]
        lines = []
        for item in sc["lines"]:
            say, text = (item["say"], item["text"]) if isinstance(item, dict) else (item, item)
            ln = measure(say)
            lines.append({"o": round(t, 3), "l": round(ln, 3), "text": text})
            narration.append({"scene": sc["name"], "offset": round(t, 3), "text": say})
            cues.append((start + t, start + t + ln, text))
            t += ln + gap
        if lines:
            t -= gap  # no pause after the last sentence; the tail follows it
        dur = round(t + sc["tail"], 2)
        timing[sc["name"]] = {"dur": dur, "start": round(start, 3), "lines": lines}
        start += dur - (fade if i < len(scenes) - 1 else 0)
    return timing, narration, cues, round(start, 2)


def spoken_words(item):
    """Words the voice speaks for one script line: the say form of a split line, since that is what is read aloud."""
    return len((item["say"] if isinstance(item, dict) else item).split())


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def tts_measure(cache, voice, rate):
    """A measure() that synthesizes each sentence once with edge-tts and returns its trimmed length."""
    import asyncio

    import edge_tts
    import imageio_ffmpeg
    import numpy as np

    def decode_len(path):
        raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", path, "-f", "s16le",
                              "-ac", "1", "-ar", str(SR), "-"], check=True, capture_output=True).stdout
        x = np.frombuffer(raw, dtype=np.int16).astype(float) / 32768
        nz = np.flatnonzero(np.abs(x) > 1e-3)  # the same trim as narrate.py
        return (nz[-1] + 1 - nz[0]) / SR if len(nz) else len(x) / SR

    def measure(say):
        key = hashlib.sha1(f"{voice}|{rate}|{say}".encode()).hexdigest()[:16]
        mp3 = os.path.join(cache, key + ".mp3")
        if not os.path.exists(mp3):
            tmp = f"{mp3}.{os.getpid()}.part"  # per process, so two runs on one cache never share a part file
            asyncio.run(edge_tts.Communicate(say, voice, rate=rate).save(tmp))
            os.replace(tmp, mp3)  # a failed request leaves no half-written cache entry
        return decode_len(mp3)

    return measure


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("outdir")
    ap.add_argument("--voice", default="en-US-GuyNeural")
    ap.add_argument("--rate", default="+5%")
    a = ap.parse_args()
    with open(a.script, encoding="utf-8") as f:
        spec = json.load(f)
    cache = os.path.join(a.outdir, "tts-cache")
    os.makedirs(cache, exist_ok=True)
    os.makedirs(os.path.join(a.outdir, "site"), exist_ok=True)

    timing, narration, cues, total = plan(spec, tts_measure(cache, a.voice, a.rate))
    speech = sum(ln["l"] for sc in timing.values() for ln in sc["lines"])
    words = 0
    for sc in spec["scenes"]:
        n = sum(spoken_words(x) for x in sc["lines"])
        words += n
        t = timing[sc["name"]]
        print(f"{sc['name']:10s} start {t['start']:6.2f}  dur {t['dur']:5.2f}  words {n:3d}")
    print(f"total {total:.2f} s; {words} spoken words in {speech:.1f} s of speech ({words / max(speech, 1e-9):.1f} words/s), "
          f"{total - speech:.1f} s of leads, pauses, and tails; a 2.5 words/s human read with the same pauses "
          f"runs about {words / 2.5 + total - speech:.0f} s")

    with open(os.path.join(a.outdir, "narration.json"), "w", encoding="utf-8") as f:
        json.dump(narration, f, indent=1)
    with open(os.path.join(a.outdir, "site", "timing.js"), "w", encoding="utf-8") as f:
        f.write("window.TIMING = " + json.dumps(timing, indent=1) + ";\n")
    with open(os.path.join(a.outdir, "subtitles.srt"), "w", encoding="utf-8") as f:
        for k, (t0, t1, text) in enumerate(cues, 1):
            f.write(f"{k}\n{srt_time(t0)} --> {srt_time(t1)}\n{text}\n\n")


if __name__ == "__main__":
    main()
