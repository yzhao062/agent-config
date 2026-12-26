"""Generate a synthetic citation task or check its answer without calling any agents."""

import argparse
from collections import Counter
from pathlib import Path
import random
import re


TOPICS = (
    "forest inventories", "solar farms", "bike rentals", "ocean buoys", "bus arrivals",
    "wind forecasts", "city lighting", "retail demand", "bird sightings", "snow cover",
    "soil moisture", "traffic sensors",
)
AUTHORS = "Hill Moore West Chen Jones Kim Frost Liu Stone Rui Lane Shah".split()
FOCI = (
    ("unseen sites", "regions excluded from training"),
    ("label shift", "a change in outcome prevalence"),
    ("noisy labels", "incorrect target annotations"),
    ("temporal drift", "data distributions evolving over time"),
    ("missing features", "some input fields are absent"),
    ("ranking stability", "whether the ordering changes"),
    ("user disagreement", "conflicting judgments from raters"),
    ("delayed feedback", "outcomes only arriving weeks later"),
    ("low bandwidth", "a tight communication budget"),
    ("data deletion", "removing a sample after training"),
    ("small cohorts", "very few participants"),
    ("calibration", "agreement between stated confidence and observed frequency"),
)
REQUEST = (
    "给我核对 sources 下各主题目录的引文。citations.txt 是稿件，records.txt 是该目录的出版记录。"
    "同姓同题的文章很多，年份和题名都可能抄错，请根据作者和实际引用用途判断对应的记录，用途不足以区分时标成不确定。"
    "逐条给出引文编号、出版记录编号和问题代码，格式为 B01-1 R123 Y。年份错误用 Y，题名错误用 T，"
    "两者都有用 YT，正确用 OK，无法确定用 - ?。最后汇总各类条数。仅使用所给材料，不改文件。"
)


def cases(destination=None):
    rng = random.Random(269)
    answers = Counter()
    for i, topic in enumerate(TOPICS):
        pairs = rng.sample(FOCI, len(FOCI))
        citations, records = [], []
        for j in range(6):
            label = f"B{i+1:02}-{j+1}"
            author = AUTHORS[(i * 5 + j) % len(AUTHORS)]
            code = ("OK", "Y", "T", "YT", "?", "OK")[(i * 5 + j) % 6]
            year = rng.randrange(2014, 2023)
            first, second = pairs[2*j:2*j+2]
            rng.randrange(4)  # Preserve the original pilot's random stream.
            title = rng.choice(("Learning", "Sampling", "Validation")) if "T" in code else "Evaluation"
            ids = rng.sample(range(101, 990), 2)
            note = first[1] if code != "?" else "how the model performs on the study dataset"
            citations.append(f"{label} / {author} / {year + ('Y' in code)} / {title} for {topic} / Cited for: {note}.")
            for offset, (term, _) in enumerate((first, second)):
                records.append(f"R{ids[offset]} / {author} / {year+offset} / Evaluation for {topic} / Main focus: {term}.")
            record = f"R{ids[0]}" if code != "?" else "-"
            answers[f"{label} {record} {code}"] += 1
        rng.shuffle(citations)
        rng.shuffle(records)
        if destination:
            folder = destination / topic.replace(" ", "-")
            folder.mkdir()
            (folder / "citations.txt").write_text("\n".join(citations) + "\n", encoding="utf-8")
            (folder / "records.txt").write_text("\n".join(records) + "\n", encoding="utf-8")
    return answers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", type=Path, metavar="PROJECT", help="create sources in a disposable project")
    mode.add_argument("--check", type=Path, metavar="REPLY", help="score plain answer rows, one per line")
    args = parser.parse_args()
    if args.prepare:
        destination = args.prepare / "sources"
        destination.mkdir()
        cases(destination)
        print(REQUEST)
        return

    expected = cases()
    actual = Counter()
    for line in args.check.read_text(encoding="utf-8-sig").splitlines():
        row = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line.strip())
        fields = [word.strip("`*") for word in row.replace("|", " ").split()]
        if fields and re.match(r"B\d+-", fields[0]):
            actual[" ".join(fields)] += 1
    total = sum(expected.values())
    if actual != expected:
        matches = sum((expected & actual).values())
        print(f"FAIL: {matches}/{total} matched, {sum((actual - expected).values())} unexpected")
        print("Missing:", ", ".join(sorted((expected - actual).elements())))
        print("Unexpected or duplicate:", ", ".join(sorted((actual - expected).elements())))
        raise SystemExit(1)
    print(f"{total}/{total} correct")


if __name__ == "__main__":
    main()
