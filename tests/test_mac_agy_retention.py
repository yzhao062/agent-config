"""Private mac-storage-audit Agy retention: brain folders follow deleted conversations."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

if os.name == "nt":
    raise unittest.SkipTest("the Mac storage audit does not run on Windows")

SCRIPT = Path(__file__).resolve().parents[1] / "reference-skills" / "mac-storage-audit" / "scripts" / "agy_retention.py"
spec = importlib.util.spec_from_file_location("agy_retention", SCRIPT)
ar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ar)

IDS = [f"0000000{i}-0000-4000-8000-00000000000{i}" for i in range(1, 5)]  # oldest first
SUB = "0000000c-0000-4000-8000-00000000000c"  # a subagent of IDS[0]
needs_dir_fd = unittest.skipUnless(ar.RMTREE_DIR_FD, "--apply needs Python 3.11 or newer")

# Stands in for `agy conversations clean`, reading the store under $HOME. A
# keep-recent dry run lists all but the newest N main conversations, with SUB
# under IDS[0], and prints Agy's summary counts. Explicit ids delete those
# databases (SUB with IDS[0]) and leave brain/ alone; an unknown id fails the
# whole call.
FAKE_AGY = textwrap.dedent("""\
    import os, sys, time
    conv = os.path.join(os.environ["HOME"], ".gemini", "antigravity-cli", "conversations")
    sub, parent = "%s", "%s"
    assert sys.argv[1:3] == ["conversations", "clean"], sys.argv
    args = sys.argv[3:]
    with open(os.path.join(os.environ["HOME"], "calls.log"), "a") as log:
        log.write(" ".join(args) + "\\n")
    if os.environ.get("FAKE_FAIL"):
        sys.stderr.write("boom\\n")
        sys.exit(3)
    if "--keep-recent" in args:
        assert "--dry-run" in args, args
        keep = int(args[args.index("--keep-recent") + 1])
        mains = sorted((n[:-3] for n in os.listdir(conv) if n.endswith(".db") and n[:-3] != sub),
                       key=lambda c: os.path.getmtime(os.path.join(conv, c + ".db")), reverse=True)
        old = mains[keep:]
        if not old:
            print("No conversations matched.")
            sys.exit(0)
        with_sub = parent in old and os.path.exists(os.path.join(conv, sub + ".db"))
        print(f"Matched {len(old)} main conversation(s) and {int(with_sub)} subagent(s) to delete (1 KB on disk):")
        print("  ID   SIZE   MODIFIED   ROLE   TITLE")
        for cid in old:
            print(f"  {cid}   1 KB   2026-11-20   main   t")
            if cid == parent and with_sub and not os.environ.get("FAKE_HIDE_SUB"):
                print(f"  └─ {sub}   1 KB   2026-11-20   subagent   t")
        touch = os.environ.get("FAKE_TOUCH")
        if touch:
            time.sleep(0.01)
            os.utime(os.path.join(conv, touch + ".db"))
        print("Dry run only; no changes made.")
        sys.exit(0)
    ids = [a for a in args if not a.startswith("-")]
    if any(not os.path.exists(os.path.join(conv, c + ".db")) for c in ids):
        sys.stderr.write("Error: conversation not found\\n")
        sys.exit(1)
    also = os.environ.get("FAKE_ALSO_DELETE")
    if also:
        os.remove(os.path.join(conv, also + ".db"))
    stop = int(os.environ.get("FAKE_STOP_AFTER", len(ids)))
    for cid in ids[:stop]:
        os.remove(os.path.join(conv, cid + ".db"))
        if cid == parent and os.path.exists(os.path.join(conv, sub + ".db")):
            os.remove(os.path.join(conv, sub + ".db"))
    if stop < len(ids):
        sys.stderr.write("interrupted\\n")
        sys.exit(1)
    print(f"Deleted {len(ids)} conversation(s), reclaimed 1 KB.")
""") % (SUB, IDS[0])


class AgyRetentionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "home"
        self.store = self.home / ".gemini" / "antigravity-cli"
        (self.store / "conversations").mkdir(parents=True)
        (self.store / "brain").mkdir()
        for i, cid in enumerate(IDS):
            self.add_conversation(cid, 1_000_000 + i)
        self.add_conversation(SUB, 1_000_000)
        self.agy = self.root / "agy"
        self.agy.write_text(f"#!{sys.executable}\n" + FAKE_AGY)
        self.agy.chmod(0o755)

    def add_conversation(self, cid, mtime):
        db = self.store / "conversations" / f"{cid}.db"
        db.write_bytes(b"x" * 10)
        os.utime(db, (mtime, mtime))
        (self.store / "brain" / cid / "scratch").mkdir(parents=True)
        (self.store / "brain" / cid / "scratch" / "out.txt").write_text(cid)

    def run_script(self, *extra, env=None, agy=None):
        argv = ["agy_retention.py", "--home", str(self.home), "--agy", str(agy or self.agy), *extra]
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), mock.patch.dict(os.environ, env or {}), \
                contextlib.redirect_stdout(out):
            code = ar.main()
        return code, json.loads(out.getvalue())

    def brains(self):
        return sorted(p.name for p in (self.store / "brain").iterdir())

    def calls(self):
        log = self.home / "calls.log"
        return log.read_text().splitlines() if log.exists() else []

    def test_preview_lists_ids_and_deletes_nothing(self):
        code, report = self.run_script("--keep-recent", "2")
        self.assertEqual((code, report["applied"], report["preview_complete"]), (0, False, True))
        self.assertEqual(report["matched_ids"], [IDS[1], IDS[0], SUB])
        self.assertEqual(self.brains(), sorted(IDS + [SUB]))
        self.assertEqual(len(self.calls()), 1)

    def test_incomplete_preview_fails_without_apply(self):
        code, report = self.run_script("--keep-recent", "2", env={"FAKE_HIDE_SUB": "1"})
        self.assertEqual((code, report["preview_complete"]), (1, False))
        self.assertIn("error", report)
        self.assertEqual(report["matched_ids"], [IDS[1], IDS[0]])

    def test_preview_counts_must_match_rows(self):
        self.assertTrue(ar.preview_complete("No conversations matched.", []))
        self.assertTrue(ar.preview_complete("Matched 1 main conversation(s) and 1 subagent(s) to delete:",
                                            [(IDS[0], False), (SUB, True)]))
        self.assertFalse(ar.preview_complete("Matched 1 main conversation(s) and 1 subagent(s) to delete:",
                                             [(IDS[0], False)]))
        self.assertFalse(ar.preview_complete("Matched 2 main conversation(s) to delete:", []))
        self.assertFalse(ar.preview_complete("Matched 0 main conversation(s) and 1 subagent(s) to delete:",
                                             [(SUB, True)]))
        self.assertFalse(ar.preview_complete("", []))

    @needs_dir_fd
    def test_no_match_deletes_nothing(self):
        code, report = self.run_script("--keep-recent", "10", "--apply")
        self.assertEqual((code, report["matched"], report["applied"]), (0, 0, False))
        self.assertEqual(len(self.calls()), 1)

    @needs_dir_fd
    def test_apply_deletes_previewed_ids_and_their_brains(self):
        code, report = self.run_script("--keep-recent", "2", "--apply")
        self.assertEqual(code, 0)
        self.assertEqual(self.calls()[1].split(), ["--yes", IDS[1], IDS[0]])
        self.assertEqual((report["conversations_removed"], report["brains_removed"]), (3, 3))
        self.assertEqual(self.brains(), sorted(IDS[2:]))

    @needs_dir_fd
    def test_incomplete_preview_deletes_nothing(self):
        code, report = self.run_script("--keep-recent", "2", "--apply", "--protect", SUB,
                                       env={"FAKE_HIDE_SUB": "1"})
        self.assertEqual((code, report["preview_complete"], report["applied"]), (1, False, False))
        self.assertEqual(len(self.calls()), 1)
        self.assertEqual(self.brains(), sorted(IDS + [SUB]))

    @needs_dir_fd
    def test_protected_subagent_skips_the_run(self):
        code, report = self.run_script("--keep-recent", "2", "--apply", "--protect", SUB)
        self.assertEqual((code, report["protected_matched"]), (0, [SUB]))
        self.assertIn("skipped", report)
        self.assertEqual(len(self.calls()), 1)
        self.assertEqual(self.brains(), sorted(IDS + [SUB]))

    @needs_dir_fd
    def test_protected_id_outside_deletion_set_does_not_block(self):
        code, report = self.run_script("--keep-recent", "2", "--apply", "--protect", IDS[3])
        self.assertEqual((code, report["brains_removed"]), (0, 3))

    @needs_dir_fd
    def test_conversation_changed_after_preview_is_left_out(self):
        code, report = self.run_script("--keep-recent", "2", "--apply", env={"FAKE_TOUCH": IDS[1]})
        self.assertEqual((code, report["groups_left_out_active_or_changed"]), (0, 1))
        self.assertEqual(self.calls()[1].split(), ["--yes", IDS[0]])
        self.assertEqual(self.brains(), sorted(IDS[1:]))

    @needs_dir_fd
    def test_open_wal_file_leaves_out_its_group(self):
        # A running conversation writes <id>.db-wal while <id>.db keeps its old mtime.
        wal = self.store / "conversations" / f"{SUB}.db-wal"
        wal.write_bytes(b"x")
        os.utime(wal, (1_000_000, 1_000_000))
        code, report = self.run_script("--keep-recent", "2", "--apply")
        self.assertEqual((code, report["groups_left_out_active_or_changed"]), (0, 1))
        self.assertEqual(self.calls()[1].split(), ["--yes", IDS[1]])
        self.assertIn(IDS[0], self.brains())
        self.assertTrue((self.store / "conversations" / f"{IDS[0]}.db").exists())

    @needs_dir_fd
    def test_changed_subagent_leaves_out_its_group(self):
        code, report = self.run_script("--keep-recent", "2", "--apply", env={"FAKE_TOUCH": SUB})
        self.assertEqual((code, report["groups_left_out_active_or_changed"]), (0, 1))
        self.assertEqual(self.calls()[1].split(), ["--yes", IDS[1]])
        self.assertEqual(self.brains(), sorted([IDS[0], IDS[2], IDS[3], SUB]))

    @needs_dir_fd
    def test_left_out_main_removed_elsewhere_keeps_its_brain(self):
        code, report = self.run_script("--keep-recent", "2", "--apply",
                                       env={"FAKE_TOUCH": IDS[1], "FAKE_ALSO_DELETE": IDS[1]})
        self.assertEqual(code, 0)
        self.assertEqual((report["databases_disappeared"], report["disappeared_brains_kept"]), (3, 1))
        self.assertIn(IDS[1], self.brains())

    @needs_dir_fd
    def test_unrelated_disappearance_keeps_its_brain(self):
        code, report = self.run_script("--keep-recent", "2", "--apply", env={"FAKE_ALSO_DELETE": IDS[3]})
        self.assertEqual(code, 0)
        self.assertEqual((report["disappeared_brains_kept"], report["brains_removed"]), (1, 3))
        self.assertIn(IDS[3], self.brains())

    @needs_dir_fd
    def test_failed_clean_keeps_every_brain(self):
        code, report = self.run_script("--keep-recent", "2", "--apply", env={"FAKE_STOP_AFTER": "1"})
        self.assertEqual((code, report["clean_exit"], report["brains_removed"]), (1, 1, 0))
        self.assertEqual((report["databases_disappeared"], report["disappeared_brains_kept"]), (1, 1))
        self.assertEqual(self.brains(), sorted(IDS + [SUB]))

    @needs_dir_fd
    def test_odd_names_never_reach_removal(self):
        for name in [".db", "..db", "...db", "not-an-id.db"]:
            (self.store / "conversations" / name).write_bytes(b"x")
        self.assertEqual(ar.conversation_ids(self.store), set(IDS + [SUB]))
        removed, _f, _m, _k, failed = ar.remove_brains(self.home, {"", ".", ".."})
        self.assertEqual((removed, len(failed)), (0, 3))
        self.assertEqual(self.brains(), sorted(IDS + [SUB]))

    def test_linked_store_runs_nothing(self):
        outside = self.root / "outside"
        self.store.rename(outside)
        self.store.symlink_to(outside, target_is_directory=True)
        code, report = self.run_script("--keep-recent", "2")
        self.assertEqual(code, 1)
        self.assertIn("error", report)
        self.assertEqual(self.calls(), [])

    @needs_dir_fd
    def test_linked_brain_root_removes_nothing(self):
        outside = self.root / "outside"
        (self.store / "brain").rename(outside)
        (self.store / "brain").symlink_to(outside, target_is_directory=True)
        (self.store / "conversations" / f"{IDS[0]}.db").unlink()
        removed, _f, _m, _k, failed = ar.remove_brains(self.home, {IDS[0]})
        self.assertEqual((removed, len(failed)), (0, 1))
        self.assertIn(IDS[0], [p.name for p in outside.iterdir()])

    @needs_dir_fd
    def test_linked_brain_leaf_is_not_followed(self):
        target = self.root / "elsewhere"
        target.mkdir()
        (target / "keep.txt").write_text("keep")
        brain = self.store / "brain" / IDS[0]
        (brain / "scratch" / "out.txt").unlink()
        (brain / "scratch").rmdir()
        brain.rmdir()
        brain.symlink_to(target, target_is_directory=True)
        code, report = self.run_script("--keep-recent", "2", "--apply")
        self.assertEqual(code, 1)
        self.assertEqual((report["brains_removed"], len(report["brain_failures"])), (2, 1))
        self.assertTrue((target / "keep.txt").exists())

    @needs_dir_fd
    def test_database_restored_while_sizing_keeps_brain(self):
        db = self.store / "conversations" / f"{IDS[0]}.db"
        db.unlink()

        def restore(_path):
            db.write_bytes(b"x")
            return 0

        with mock.patch.object(ar, "allocated", restore):
            removed, _f, _m, kept, failed = ar.remove_brains(self.home, {IDS[0]})
        self.assertEqual((removed, kept, failed), (0, 1, []))
        self.assertIn(IDS[0], self.brains())

    @needs_dir_fd
    def test_unreadable_conversations_keeps_brain(self):
        conv = self.store / "conversations"
        (conv / f"{IDS[0]}.db").unlink()
        self.addCleanup(conv.chmod, 0o755)

        def lock(_path):
            conv.chmod(0)
            return 0

        with mock.patch.object(ar, "allocated", lock):
            removed, _f, _m, kept, failed = ar.remove_brains(self.home, {IDS[0]})
        conv.chmod(0o755)
        self.assertEqual((removed, kept, len(failed)), (0, 0, 1))
        self.assertIn(IDS[0], self.brains())

    def test_agy_failure_is_reported(self):
        code, report = self.run_script("--keep-recent", "2", env={"FAKE_FAIL": "1"})
        self.assertEqual((code, report["preview_exit"], report["applied"]), (1, 3, False))
        self.assertEqual(self.brains(), sorted(IDS + [SUB]))

    def test_missing_agy_is_reported(self):
        code, report = self.run_script("--keep-recent", "2", agy=self.root / "no-such-agy")
        self.assertEqual((code, report["preview_exit"], report["applied"]), (1, 127, False))

    def test_arguments_are_validated(self):
        cases = [["--keep-recent", "0"], ["--keep-recent", "2", "--protect", "../x"]]
        if not ar.RMTREE_DIR_FD:
            cases.append(["--keep-recent", "2", "--apply"])
        for extra in cases:
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.run_script(*extra)


if __name__ == "__main__":
    unittest.main()
