#!/usr/bin/env python3
"""Keep only the most recent Agy conversations, with their brain folders.

Each run previews `agy conversations clean --dry-run --keep-recent N` and lists
the matched conversation ids (main conversations and their subagents),
checking that the parsed rows agree with Agy's summary counts. Without --apply
it stops there. With --apply (Python 3.11 or newer) it skips the whole cleanup
when a --protect id is in the preview. Otherwise it drops each previewed group
(a main conversation and its listed subagents) that is active (a SQLite -wal
or -shm file beside a database) or has a database that changed after the
preview started, deletes the remaining mains by id, and, only if
that call succeeds, removes the brain folder of each submitted group member
whose database is gone; Agy itself leaves brain/<id> behind (in a probe on Agy
1.5.25 neither a later `agy conversations list` nor a new run removed it).
Brain removal is relative to a brain-root descriptor opened without following
links, and each database check is relative to a conversations descriptor; a
failed check keeps the brain. The checks and the deletion run separately, and
Agy offers no lock, so Agy can still delete a conversation resumed after its
last check or a subagent attached to a selected parent after the preview. Agy
runs with HOME set to --home, so the CLI and this script read the same store.
Prints a JSON report on stdout.
"""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time

UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
ID_RE = re.compile(rf"^{UUID}$")
# One row per conversation; subagent rows start with tree glyphs.
ROW_RE = re.compile(rf"^\s*([├└│─ ]*)({UUID})\s", re.M)
SUMMARY_RE = re.compile(r"^Matched (\d+) main conversation\(s\)(?: and (\d+) subagent\(s\))?")
RMTREE_DIR_FD = sys.version_info >= (3, 11)


def store_of(home):
    return home / ".gemini" / "antigravity-cli"


def conversation_ids(store):
    return {name[:-3] for name in os.listdir(store / "conversations")
            if name.endswith(".db") and ID_RE.match(name[:-3])}


def real_dir(path):
    try:
        return stat.S_ISDIR(os.lstat(path).st_mode)
    except OSError:
        return False


def allocated(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_blocks * 512
            except OSError:
                pass
    return total


def run_agy(agy, home, args):
    try:
        proc = subprocess.run([agy, "conversations", "clean", *args], capture_output=True, text=True,
                              env={**os.environ, "HOME": str(home)})
    except OSError as exc:
        return 127, "", [], str(exc)
    lines = [line.strip() for line in proc.stdout.splitlines() if line.startswith(("Matched", "Deleted", "No "))]
    rows = [(cid, bool(glyph.strip())) for glyph, cid in ROW_RE.findall(proc.stdout)]
    return proc.returncode, lines[-1] if lines else "", rows, proc.stderr.strip()[-500:]


def preview_complete(summary, rows):
    """True when the parsed rows match the counts in Agy's summary line."""
    if len({cid for cid, _sub in rows}) != len(rows) or (rows and rows[0][1]):
        return False
    if summary.startswith("No conversations matched"):
        return not rows
    m = SUMMARY_RE.match(summary)
    subs = sum(1 for _cid, sub in rows if sub)
    return bool(m) and int(m.group(1)) == len(rows) - subs and int(m.group(2) or 0) == subs


def groups(rows):
    """Map each previewed main id to the subagent ids listed under it."""
    out, current = {}, None
    for cid, sub in rows:
        if sub and current is not None:
            out[current].append(cid)
        else:
            current = cid
            out[cid] = []
    return out


def idle_since(conv, ids, started):
    """True when every database is older than started and has no SQLite -wal or -shm file.

    Agy keeps its conversation databases in WAL mode, so a running conversation
    writes to <id>.db-wal while <id>.db keeps its old modification time.
    """
    for cid in ids:
        for name, must_exist in ((f"{cid}.db", True), (f"{cid}.db-wal", False), (f"{cid}.db-shm", False)):
            try:
                st = os.lstat(conv / name)
            except FileNotFoundError:
                if must_exist:
                    return False
                continue
            except OSError:
                return False
            if not must_exist or st.st_mtime >= started:
                return False
    return True


def open_store_dir(home, name):
    """Open .gemini/antigravity-cli/<name> under home without following links."""
    fd = os.open(home, os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in (".gemini", "antigravity-cli", name):
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
    except OSError:
        os.close(fd)
        raise
    return fd


def remove_brains(home, ids):
    """Remove brain/<id> for each id whose database is confirmed gone. Refuses linked folders."""
    removed, freed, missing, kept, failed = 0, 0, 0, 0, []
    fds = []
    try:
        fds.append(open_store_dir(home, "brain"))
        fds.append(open_store_dir(home, "conversations"))
    except OSError as exc:
        for fd in fds:
            os.close(fd)
        return removed, freed, missing, kept, [f"store directory: {exc}; nothing removed"]
    root_fd, conv_fd = fds
    brain_root = store_of(home) / "brain"
    try:
        for cid in sorted(ids):
            if not ID_RE.match(cid):
                failed.append(f"{cid!r}: not a conversation id")
                continue
            try:
                mode = os.stat(cid, dir_fd=root_fd, follow_symlinks=False).st_mode
            except FileNotFoundError:
                missing += 1
                continue
            except OSError as exc:
                failed.append(f"{cid}: {exc}")
                continue
            if not stat.S_ISDIR(mode):
                failed.append(f"{cid}: not a real directory")
                continue
            size = allocated(brain_root / cid)
            try:
                os.stat(f"{cid}.db", dir_fd=conv_fd, follow_symlinks=False)
            except FileNotFoundError:
                pass
            except OSError as exc:
                failed.append(f"{cid}: cannot check database: {exc}")
                continue
            else:
                kept += 1
                continue
            try:
                shutil.rmtree(cid, dir_fd=root_fd)
            except OSError as exc:
                failed.append(f"{cid}: {exc}")
                continue
            removed += 1
            freed += size
    finally:
        for fd in fds:
            os.close(fd)
    return removed, freed, missing, kept, failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-recent", type=int, required=True)
    parser.add_argument("--apply", action="store_true", help="Delete; without it, only the preview")
    parser.add_argument("--protect", action="append", default=[], metavar="ID",
                        help="Skip the whole cleanup if this conversation id is in the deletion set")
    parser.add_argument("--home", type=Path, default=Path.home(), help="HOME for Agy and this script")
    parser.add_argument("--agy", default="agy")
    args = parser.parse_args()
    if args.keep_recent < 1:
        parser.error("--keep-recent must be at least 1")
    if not all(ID_RE.match(cid) for cid in args.protect):
        parser.error("--protect takes conversation ids")
    if args.apply and not RMTREE_DIR_FD:
        parser.error("--apply needs Python 3.11 or newer for directory-relative removal")

    store = store_of(args.home)
    report = {"keep_recent": args.keep_recent, "applied": False}
    chain = [args.home / ".gemini", store, store / "conversations", store / "brain"]
    if not all(real_dir(p) for p in chain):
        report["error"] = "the Agy store is missing or linked; nothing run"
        print(json.dumps(report, indent=1))
        return 1

    before = conversation_ids(store)
    started = time.time()
    code, summary, rows, err = run_agy(args.agy, args.home, ["--dry-run", "--keep-recent", str(args.keep_recent)])
    matched = [cid for cid, _sub in rows]
    protected = sorted(set(args.protect) & set(matched))
    complete = preview_complete(summary, rows)
    report.update({"conversations_before": len(before), "preview_exit": code, "preview_summary": summary,
                   "preview_complete": complete, "matched": len(matched), "protected_matched": protected})
    if err:
        report["preview_stderr"] = err
    if code == 0 and not complete:
        report["error"] = "the preview rows do not match its summary; nothing deleted"
        code = 1
    if not args.apply:
        report["matched_ids"] = matched
    elif code == 0 and protected:
        report["skipped"] = "a protected conversation is in the deletion set"
    elif code == 0:
        fresh, left_out = [], 0
        for main_id, children in groups(rows).items():
            if idle_since(store / "conversations", (main_id, *children), started):
                fresh.append((main_id, children))
            else:
                left_out += 1
        report["groups_left_out_active_or_changed"] = left_out
        clean_ok = False
        if fresh:
            report["applied"] = True
            code, summary, _rows, err = run_agy(args.agy, args.home, ["--yes", *(m for m, _c in fresh)])
            report.update({"clean_exit": code, "clean_summary": summary})
            if err:
                report["clean_stderr"] = err
            clean_ok = code == 0
        gone = before - conversation_ids(store)
        submitted = {cid for main_id, children in fresh for cid in (main_id, *children)}
        deleted = gone & submitted if clean_ok else set()
        removed, freed, missing, kept, failed = remove_brains(args.home, deleted)
        report.update({"databases_disappeared": len(gone), "conversations_removed": len(deleted),
                       "disappeared_brains_kept": len(gone - deleted),
                       "brains_removed": removed, "brain_gb_freed": round(freed / 1e9, 3),
                       "brains_missing": missing, "brains_kept_database_present": kept,
                       "brain_failures": failed})
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 1 if code != 0 or report.get("brain_failures") else 0


if __name__ == "__main__":
    sys.exit(main())
