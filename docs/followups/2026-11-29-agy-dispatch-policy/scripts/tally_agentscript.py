"""Tally the session classification in agy logs written by /vet and prun dispatches.

Each dispatcher passes --log-file <state-dir>/agy.log. Agy writes
"Creating new cascade trajectory (agentScript=<bool>)" when it opens a conversation
and "Language server version: <v>" near the top of the log.

Usage: python tally_agentscript.py [since YYYY-MM-DD, default 2026-11-20] [root ...]
Default roots: $TMPDIR and /private/tmp.
"""
import collections
import datetime
import os
import re
import sys

since = sys.argv[1] if len(sys.argv) > 1 else "2026-11-20"
roots = sys.argv[2:] or [os.environ.get("TMPDIR", "/tmp"), "/private/tmp"]
cutoff = datetime.datetime.strptime(since, "%Y-%m-%d").timestamp()

classify = re.compile(r"Creating new cascade trajectory \(agentScript=(true|false)\)")
version = re.compile(r"Language server version: (\d+\.\d+\.\d+)")

seen = set()
counts = collections.Counter()
by_key = collections.Counter()
for root in roots:
    for dirpath, _dirs, files in os.walk(root):
        if "agy.log" not in files:
            continue
        path = os.path.realpath(os.path.join(dirpath, "agy.log"))
        if path in seen:
            continue
        seen.add(path)
        try:
            if os.path.getmtime(path) < cutoff:
                continue
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            continue
        counts["total"] += 1
        labels = set(classify.findall(text))
        if not labels:
            counts["no-line"] += 1
            continue
        cls = "true" if "true" in labels else "false"
        counts[cls] += 1
        m = version.search(text)
        kind = "vet" if "implement-review" in path else "prun" if "prun-task" in path else "other"
        by_key[(m.group(1) if m else "?", kind, cls)] += 1

print(f"agy.log files since {since}: total={counts['total']} "
      f"agentScript=true:{counts['true']} agentScript=false:{counts['false']} "
      f"no-line:{counts['no-line']}")
for (ver, kind, cls), n in sorted(by_key.items()):
    print(f"{n:5d}  agy {ver:7s} {kind:5s} agentScript={cls}")
