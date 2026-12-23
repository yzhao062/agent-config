---
name: bibref-verify
description: Use when auditing a paper's existing .bib for hallucinated citations or stale metadata before submission, especially when bib entries came from co-authors or automated tools and may include fabricated authors, future arXiv IDs, or preprints already published in peer-reviewed venues. Companion to bibref-filler (which adds new citations); this skill audits existing ones.
---

# bibref-verify

## Overview

Audits an existing `.bib` for hallucinated citations and stale metadata. Output: a single `REFERENCE-CHECK.md` with audit findings and ready-to-paste BibTeX fixes. **Read-only on the `.bib` file**; the user applies fixes manually.

Claude Code or Codex can coordinate the audit. Use `bibref-filler` to add citations during drafting.

## When to Use

- Paper or proposal is approaching submission for a venue that desk-rejects on hallucinated citations (NeurIPS, ICML, ICLR, KDD, NSF, NIH, etc.)
- The `.bib` contains entries the user did not personally add (co-author contributions, automated bib generators, AI assistants)
- Suspected failure modes: arXiv IDs with future `YYMM`, BibTeX keys that look like raw arXiv IDs, papers cited as `arxiv preprint` that may have been published since
- The user wants a third-party verification trail for reviewer scrutiny

Skip when: the paper is in early draft and most citations are placeholder; the bib has fewer than 10 entries (manual review is faster); the user only needs to ADD new citations (use `bibref-filler` if available).

## Pipeline

Use a fixed copy of the input for all passes. Record the source path and hash. Use a private scratch directory for the run unless the parent workflow supplies one. Respect project and parent restrictions on sharing. If the source changes mid-run, report coverage for the snapshot only.

| Pass | Method | Output |
|---|---|---|
| A. Source checks | Compare each entry with its canonical source, serially or with authorized workers | Evidence and verdict for each key |
| B. S2 cross-verification | Run `<python> <skill-dir>/scripts/verify-bib-s2.py <snapshot.bib> --out <bib-dir>/S2-VERIFY-REPORT.md` from the project root with the project interpreter. The helper uses an arXiv batch and a title-search fallback at similarity ≥ 0.85. | `<bib-dir>/S2-VERIFY-REPORT.md` |
| C. Independent review | Use `implement-review` for one round on the consolidated report alone | Actual reviewer identities, review paths and coverage |
| D. Dispute checks | Recheck factual challenges from each Pass C reviewer at canonical sources | CONFIRMED, REFUTED or INCONCLUSIVE for each challenge |

After all passes, write the final `<bib-dir>/REFERENCE-CHECK.md`. Keep the exact draft reviewed in Pass C with its reviews in a separate run subdirectory.

### Execution for Passes A and D

The coordinator can perform these checks serially. With delegation authorized, use the requested native agents or `prun` pool. Split Pass A into `ceil(N/24)` contiguous chunks of whole entries (up to eight workers at a time). Use one check per disputed claim in D. Give workers only the assigned inputs and require read-only checks with results returned to the coordinator. Save each result and its source range. Check coverage against the snapshot, including duplicate keys. Recheck gaps locally or label them INCONCLUSIVE.

Use `prun`'s registry resolution, exit checks and actual-model records for its units. For native Claude workers, pass the `worker` model resolved by `<python> <resolver> resolve --family claude --role worker --field model` and compare each transcript's `message.model` to that alias using `agent-models` matching rules. Find `<resolver>` at `.agent-config/repo/scripts/agent_models.py` in a consumer or `scripts/agent_models.py` in a source repo. If unavailable, stop that dispatch and name the missing registry. For native Codex workers, use the session's inherited settings and record what the host reports. Report `MODEL-MISMATCH` or `MODEL-UNVERIFIED` when the model differs or cannot be confirmed.

### Pass A details

For every entry, compare the title, complete author list, year, venue and identifier with the publication record. Save a row with the key, source line, compared values, canonical URL, verdict (VERIFIED, DRIFT, REFUTED or INCONCLUSIVE) and any unresolved reason. Check for future arXiv dates, reused IDs with differing authors, unclear venues for current or future years, unusually long author lists (25+ outside consortia) and placeholders. A database hit alone cannot verify the authors.

### Pass B known false positives

S2 has weak indexing for several categories. Treat S2 NOT-FOUND on these as INCONCLUSIVE, not HALLUCINATION:

- **Books and pre-arXiv-era papers** (Hebb 1949, Shannon 1948, Cover 2006, Newman 2010, Lovasz 1993, etc.). Title-search picks the wrong paper, producing AUTHOR-MISMATCH or YEAR-MISMATCH.
- **Transformer Circuits Thread web posts** (`elhage2021mathematical`, `Bricken2023Monosemanticity`, `Templeton2024ScalingMonosemanticity`, `ameisen2025circuit`). S2 does not index TCT.
- **Diacritics encoding mismatches** — bib `\'i` vs S2 `í` causes substring-match failure even when the names refer to the same person (e.g., `garc\\ia-perez` vs `garcía-pérez`).
- **Version-year mismatches** — S2 sometimes returns the arXiv-preprint year rather than the final journal or proceedings year. The bib year is usually correct for the published version; do not auto-flag as DRIFT without web verification.
- **Short or generic-title matches** — for older or broad-topic works (e.g., classical theorems cited by short title), S2 title-search may pick a related-but-wrong paper. Verify against the canonical publisher page before classifying as DRIFT or REFUTED.
- **GitHub issue and pull-request citations** — bib keys that point to a GitHub-repository issue or PR (typical patterns: `<repo>-<number>`, `<owner-repo>-<number>`, or a `url` field linking to `github.com/<owner>/<repo>/{issues,pull}/<n>`) cite real artifacts that S2 does not index. Common in benchmark and robustness papers that ground each subtype to a documented production failure. Verify via direct WebFetch of the issue URL.
- **Vendor product or SDK documentation pages** — model-spec, API-reference, and product-doc citations (e.g., model spec pages on a vendor's `docs/` site, SDK reference pages, public roadmap entries) are not S2-indexable. Verify via WebFetch of the URL itself.

Verify these via Pass A's web-search results or by direct WebFetch of the publication page.

### Pass C handoff

Prepare `REFERENCE-CHECK.md` in a fresh run subdirectory with Pass A's per-entry evidence and Pass B's results or gaps. Send only that report to independent reviewers. Where staging is required, stage only the report in a fresh temporary Git workspace outside the project. Leave the user's index, manuscript and bibliography untouched.

Follow `implement-review` for channel, reviewer selection, model settings, failover and validation. Exclude the coordinating family, including when Codex leads. A worker result cannot count as an independent review. For each accepted current-round review record its actual family, model evidence, review path, draft hash and keys checked. Preserve missing or unverified seats as gaps. Count duplicate runs by one family only once.

Ask each reviewer to:
1. Check every REFUTED and DRIFT classification against the canonical source.
2. Spot-check 5 to 10 VERIFIED entries for false negatives, or all if fewer.
3. Judge the recommended fixes and identify disputed keys, fields and sources.

### Pass D triggers (conditional)

Run D for every factual dispute raised by any accepted reviewer, including a replacement. Link each challenge to its review and entry. Fetch the cited source or locate the canonical record, compare the disputed fields with the snapshot and record whether the evidence confirms or refutes the challenge. If evidence is unavailable or conflicting, keep the claim INCONCLUSIVE. With no factual disputes, mark D as unnecessary. If C yielded no valid review, mark D as skipped.

## Consolidation: REFERENCE-CHECK.md format

Single Markdown file at `<bib-dir>/REFERENCE-CHECK.md`. Sections in this order:

1. **Header** — date, methods table (4 passes), source bib path, status line ("check only, no edits to the .bib file")
2. **Global summary** — severity counts table (HALLUCINATION / DRIFT-venue / DRIFT-metadata / INCONCLUSIVE / VERIFIED) with totals that sum to the bib entry count
3. **Red — HALLUCINATION** — must-fix entries with real arXiv IDs but fabricated authors. One row per entry: `Key (line) | Real authors | bib's authors | Action`. Include a ready-to-paste corrected `@type{}` block for each.
4. **Yellow — DRIFT (venue upgrade)** — arXiv preprints already published. One row per entry: `Key | Now published in (venue, year, vol/issue/article-id, DOI)`. Include corrected entry block.
5. **Yellow — DRIFT (metadata error)** — year, pages, co-author list, or BibTeX field-layout errors. Include corrected entry block.
6. **Gray — INCONCLUSIVE** — textbooks S2 cannot index, `(in preparation)` placeholders. No fix action; user discretion.
7. **Retracted claims** (only if any) — Pass-A findings overturned by Passes B/C/D, kept for traceability.
8. **Side findings** — duplicate keys; same paper with two different keys; cite-vs-bib gap. Out of audit scope but worth flagging.
9. **Verification artifacts.** List the snapshot hash, coordinator, per-key evidence, S2 report when produced, actual reviews and dispute results, including coverage gaps. Give the exact command to rerun the script.

Give a fenced BibTeX fix only when the correction is verified. Example:

```bibtex
@inproceedings{huben2024sparse,
  title={Sparse Autoencoders Find Highly Interpretable Features in Language Models},
  author={Huben, Robert and Cunningham, Hoagy and Smith, Logan Riggs and Ewart, Aidan and Sharkey, Lee},
  booktitle={The Twelfth International Conference on Learning Representations},
  year={2024}
}
```

## Required infrastructure

- `<skill-dir>/scripts/verify-bib-s2.py`, where `<skill-dir>` is the directory containing this `SKILL.md` (`skills/bibref-verify` in a source checkout, `.claude/skills/bibref-verify` after pack deployment); uses Python stdlib only, no third-party deps
- `S2_API_KEY` in `.env` at the repo root (or as a user-level env var)
- Independent review through `implement-review` (Terminal-relay or Auto-terminal)
- Web search and direct source access for A, C and D

Graceful degradation:
- Without `S2_API_KEY`, skip B. Record API errors and partial S2 coverage even when the helper exits successfully.
- When a route is unavailable, retain completed work. Warn the user and mark missing checks in the report. Missing web evidence leaves affected claims INCONCLUSIVE. Missing independent review leaves the audit incomplete.

## Output location

By default, `<bib-dir>` is the source bibliography directory. A parent workflow may direct both reports to its run directory. Reference only current-run outputs.

Mark any skipped required check, model warning or missing coverage in the status line of `REFERENCE-CHECK.md`. Identify each affected pass and reason.

For paper submodules (Overleaf-bridged), this places the reports inside the submodule directory. The submodule's `git status` will show the files as untracked. The user decides whether to commit and push to Overleaf or keep local-only.

## Common mistakes

| Mistake | Fix |
|---|---|
| Skipping Pass B because "Pass A already covered web-search" | S2 catches venue-upgrade misses Pass A consistently misses (~5/144 in observed cases). The two are independent sources, not redundant. |
| Treating S2 NOT-FOUND on books / pre-arXiv papers as a hallucination signal | Whitelist these categories (see Pass B section). S2 does not index them well. |
| Modifying the `.bib` during the audit | The skill is audit-only by design. All fixes are user-applied via copy-paste from `REFERENCE-CHECK.md`. |
| Auto-committing the report to a paper submodule | The report is local-by-default. Some collaborators do not want the audit visible in Overleaf history; let the user decide. |
| Hardcoding `python` as the interpreter on Windows | The Windows Store stub for `python` may not work. Use the user's miniforge / conda Python explicitly, e.g., `C:/Users/<u>/miniforge3/envs/py312/python.exe`. |

## Security notes

- `S2_API_KEY` is account-level read-only access to public papers; leakage risk is low (someone could spend the user's rate limit budget) but the key still belongs in `.env`, not in the repo
- Keep the original `.bib` read-only and retain working evidence in the run directory.
- Reports placed inside paper submodules push to Overleaf if the user commits them — flag this before commit

## Real-world impact

Case A: 144-entry academic-paper bib (typical NeurIPS-style submission):
- Pass A flagged 4 hallucinated entries (real arXiv IDs with fabricated author lists) and 9 metadata DRIFTs; 2 of those Pass-A claims were later retracted by Codex after independent web verification
- Pass B caught 5 venue-upgrade misses Pass A had not detected (arXiv preprints already accepted at peer-reviewed venues)
- Pass C confirmed convergence after resolving S2's expected false positives via targeted WebFetch
- Pass D (1 round, 5 parallel agents) verified all 5 of Codex's disputed claims
- Final: 4 HALLUCINATION + 16 DRIFT + 2 INCONCLUSIVE + 122 VERIFIED

Case B: 55-entry bib with heavy non-academic citations (~33% GitHub issues / vendor-doc URLs):
- Pass B returned 18 NOT-FOUND, all confirmed false positives via Pass A (GitHub issues + vendor docs are not S2-indexable)
- Pass A flagged 1 HALLUCINATION where the bib's author list shared only 2 of 9 names with the real published paper's author list, plus 8 DRIFTs across issue-paraphrase mischaracterization, venue/title drift, missing arXiv ID, and editorial paraphrase
- Pass C confirmed all classifications and caught report-internal arithmetic errors; no factual pushback so Pass D did not trigger
- Final: 1 HALLUCINATION + 8 DRIFT + 0 INCONCLUSIVE + 46 VERIFIED. Demonstrates the skill scales to bibs with heavy non-academic citations as long as Pass B false positives are correctly classified.
