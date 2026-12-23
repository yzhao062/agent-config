# Harness handoff, 2026-12-22

Start with the submission bibliography check below. [Issue #7](https://github.com/yzhao062/agent-config/issues/7) tracks the wider goal of switching between Codex and Claude Code without losing work or changing who writes or reviews. The four items here remain open after the December rollout. They are proposed fixes, not changes to the current workflow.

## Verified baseline

| Repository | Revision | Evidence |
|---|---|---|
| agent-config | `12e6672` | [All 11 validation jobs passed](https://github.com/yzhao062/agent-config/actions/runs/51225828445) |
| anywhere-agents | `518b881` at rollout, then `8b52953` | [All 11 validation jobs passed](https://github.com/yzhao062/anywhere-agents/actions/runs/51235252208) and [docs built](https://github.com/yzhao062/anywhere-agents/actions/runs/51235252380) after the CLI fix |
| agent-pack | `e51c1ab` | [Both validation jobs passed](https://github.com/yzhao062/agent-pack/actions/runs/51225699732) |
| agent-style | `v0.9.0` | Consumer locks matched the published tag at `c49f1ab` |

The combined changes went through five rounds of review. Both independent reviewers approved the final revision. The subsequent read-only audit used six Agy units and one follow-up. All seven dispatchers exited successfully with matching model evidence. The audit used synthetic inputs for failure cases and did not assess live manuscripts or reviews.

All 25 distinct consumer projects completed all eight bootstrap phases. For each project, 155 managed skill files, both bootstrap scripts and the model registry matched the source snapshot. That covers 3,950 comparisons. Local overrides can still take precedence. The strict source and wheel mirror check passed.

**Windows CI is resolved.** [The earlier run](https://github.com/yzhao062/anywhere-agents/actions/runs/51225865411) failed when redirected CP1252 output could not encode an icon. The CLI now retains the status text and omits unsupported icons. Both cached and missing-cache tests passed on [Windows Python 3.12](https://github.com/yzhao062/anywhere-agents/actions/runs/51235252208/job/158258137773) and [3.13](https://github.com/yzhao062/anywhere-agents/actions/runs/51235252208/job/158258137290). The follow-up changed only the Python CLI and its tests. No consumer refresh was needed for that commit.

## Next fixes in recommended order

### 1. Check the bibliography the submitted document actually loads

In `skills/bibref-filler/scripts/check_cite_keys.py`, the scanner keeps both arms of unknown conditions. That helps find citations but lets an inactive resource satisfy a missing key. The checker returned success when the target's compiled bibliography omitted the only file containing the key.

- [ ] Add a two-target regression in `tests/test_active_bibliography.py`. Put one key only in the draft bibliography and cite it outside the conditional. The submission build must flag the missing key. The draft build should accept it.
- [ ] When a condition controls resource selection and the scanner cannot resolve it, ask for explicit active files. Use the target's fresh `.aux` or `.bcf` and pass `--bib` for each active local file. Keep the quick path for ordinary documents and leave macro expansion to TeX.
- [ ] Check the opposite error too. A valid entry immediately after `@string`, `@preamble` or `@comment` can be lost by the entry matcher. Compare against BibTeX output.
- [ ] Keep the checker and tests in sync across agent-config and agent-pack. Preserve the separation between curated and working bibliographies.

### 2. Prevent writes from interrupted workers after a retry

The Agy and Claude dispatchers correctly recorded 143 after SIGTERM, and monitoring reported failure. A background descendant that had lost its parent still wrote a delayed marker. Until fixed, retry in a fresh workspace with a fresh result path. An exit record alone cannot establish that all writers have stopped.

- [ ] In `skills/prun/scripts/dispatch-task-{agy,claude}.py`, test a separate POSIX process group and check group liveness after the grace period. Include a descendant that ignores SIGTERM. Assert that the marker never appears after cleanup. Document the limit for processes that start their own session.
- [ ] Cover interruption during Agy preflight and a closed stderr pipe during SIGHUP. Compare the process exit with `dispatch-exit` and check the monitor outcome. Preserve inherited `nohup` behavior. Update `skills/prun/references/state-recovery.md` to match observed guarantees.

### 3. Bind the review result to the successful attempt

Synthetic review runs accepted a reported model mismatch on some routes. A failed retry could also leave a new route record beside the previous report. All 12 cross-family writer and reviewer pairs worked in the synthetic matrix, and all four self-review attempts were rejected. Preserve that behavior.

- [ ] Test a wrong model, wrong effort, missing evidence, a short response and a failed second round after a successful first round. Reject explicit mismatches. Label unavailable evidence separately. Keep requested and observed settings distinct.
- [ ] Publish a successful round only after checking the writer, draft, runtime evidence and final response. A resumed coordinator should be able to identify the last successful report without relying on file timestamps.

### 4. Distinguish pack repair from complete bootstrap

The [Python CLI recovery path](https://github.com/yzhao062/anywhere-agents/blob/8b52953/packages/pypi/anywhere_agents/cli.py#L440-L460) can return 0 after a genuine pack repair even though the shell stopped before project settings, user settings and hooks. The ledger still says `completed: false`. The Windows output fix did not change this path.

- [ ] Use an isolated home, a local upstream whose composer exits 7 and a deployable cached pack. Run the actual bundled repair. Check the fresh ledger and the installed files. Without a usable cache, both offline controls preserved exit 7.
- [ ] Preserve successful direct `pack verify --fix` behavior. For full bootstrap, return an incomplete result when the later phases were skipped, or finish and verify those phases before reporting success.

## Constraints for the next session

The active coordinator writes and handles routine edits without a second reader. For substantive prose, keep the single independent readability pass advisory. Respect coauthor voice and existing local overrides. Keep model and effort choices in `user/agent-models.json`. Follow the [writing harness map](../writing-harness-map.md) for writing changes.

Start with synthetic failing tests in the owning repository. Check the shared source and bundled copies with `bash scripts/check-parity.sh` from agent-config. Check consumer-specific changes in their own repositories. The installation checks above used disposable projects. Never run consumer bootstrap in either source checkout.
