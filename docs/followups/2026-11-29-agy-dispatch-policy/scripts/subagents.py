"""Count subagent tool calls in the stream logs of real Agy dispatches.

A real Agy run is a /vet or prun state directory whose agy.log has a
"Language server version:" line; test-suite stubs, Codex and Grok prun units,
and empty captures are skipped. Tool calls are stream events whose
"tool_name" is define_subagent or invoke_subagent (the tool list declared at
session start also names both, so a plain substring match overcounts).
"""
import collections, datetime, os, pathlib, re
cut = datetime.datetime(2026, 11, 20).timestamp()
call = re.compile(r'"tool_name":"(define_subagent|invoke_subagent)"')
tn = re.compile(r'"tool_name":"invoke_subagent"[^\n]*?"type_name":"([^"]+)"')
version = re.compile(r"Language server version: (\d+\.\d+\.\d+)")
c = collections.Counter(); types = collections.Counter(); seen = set()
for root in (os.environ.get("TMPDIR", "/tmp"), "/private/tmp"):
    for d, _, fs in os.walk(root):
        if "tail" not in fs or not ("prun-task" in d or "implement-review-gemini" in d):
            continue
        p = pathlib.Path(d, "tail").resolve()
        if p in seen or p.stat().st_mtime < cut:
            continue
        seen.add(p)
        log = pathlib.Path(d, "agy.log")
        v = version.search(log.read_text(errors="replace")) if log.exists() else None
        if not v:
            continue
        c["real agy runs"] += 1
        if tuple(map(int, v.group(1).split("."))) >= (1, 5, 17):
            c["on 1.5.17+"] += 1
        t = p.read_text(errors="replace")
        for n in set(call.findall(t)):
            c["runs calling " + n] += 1
        for m in set(tn.findall(t)):
            types[m] += 1
print(dict(c)); print("invoke_subagent type_name per run:", dict(types))
