# agent-config

Personal shared configuration for Codex and Claude Code. Not intended for general use.

## Relationship with `anywhere-agents` (long-term co-maintenance)

This repo is the **canonical source** of shared agent configuration. Its **sanitized public downstream** lives at [`yzhao062/anywhere-agents`](https://github.com/yzhao062/anywhere-agents) and ships the subset safe for general audiences — no USC-internal content, no `reference-skills/`, no archived planning artifacts.

**Sibling repos in the same family**:

- [`yzhao062/anywhere-agents`](https://github.com/yzhao062/anywhere-agents): the public consumer and STRICT-parity mirror of ac for everything except maintainer-only docs (`pack-architecture.md`, `vision.md`, `anywhere-agents.md`, `archive/`). PyPI / npm distribution lives here.
- [`yzhao062/agent-style`](https://github.com/yzhao062/agent-style): the writing rule pack composed into every consumer's `AGENTS.md` by default. 21 rules (12 classic + 9 LLM-observed) with BAD -> GOOD examples per rule.
- [`yzhao062/agent-pack`](https://github.com/yzhao062/agent-pack): public reference example for third-party pack authors. Declares 3 packs (`profile` passive, `paper-workflow` passive, `acad-skills` active) using the v2 manifest schema. Doubles as the v0.5.0 remote-fetch acceptance test for `anywhere-agents`. Personal context that used to live only in this repo's `AGENTS.md` section "User Profile" and section "Submodule Workflow" is migrating here so new projects can bootstrap from `aa + agent-pack` rather than from ac directly.

> The two repos co-evolve. Most meaningful changes to shared components (bootstrap, `implement-review`, `my-router`, guard hook, writing defaults, Git safety rules, session checks) should land here first, then be **backported** into `anywhere-agents` on the next public release cut. Skipping the backport lets the public release drift — users stop getting improvements that the author is already using daily.

Read before touching either repo:

- [`anywhere-agents.md`](anywhere-agents.md) — canonical source rule, "what gets copied" table, 13-step release workflow, package/asset ownership.
- [`docs/specs/open-source-framework.md`](docs/specs/open-source-framework.md) — the historical release plan plus the dated post-v1.0 update (npm/PyPI CLI policy).
- [`yzhao062/anywhere-agents/RELEASING.md`](https://github.com/yzhao062/anywhere-agents/blob/main/RELEASING.md) — the public-facing release steps (tag → build → publish to PyPI + npm → verify). Use this after the backport is staged.

**Every release of `anywhere-agents` is paired with a doc update here.** If you change the two-repo policy (what gets copied, canonical-source rule, release workflow), update `anywhere-agents.md` in the same commit.

## What This Repo Does

Other project repos bootstrap from this repo to get shared agent defaults and skills. The bootstrap script (defined in `AGENTS.md`) fetches:

- **`AGENTS.md`** — the shared rule baseline (bootstrap, precedence, agent roles, git safety and the mechanical gates, shell style, writing and formatting defaults, skills, environment, session banner); byte-identical to the `anywhere-agents` copy, with the maintainer's own lines in `AGENTS.local.md`
- **`CLAUDE.md` and `agents/codex.md`** — regenerated on every bootstrap run from `AGENTS.md` via `scripts/generate_agent_configs.py`
- **`skills/`** — shared skills (e.g., `bibref-filler`, `editable-figure`)
- **`.claude/commands/`** — Claude Code pointer commands for shared skills
- **`.claude/settings.json`** — shared Claude project defaults (permissions, attribution, etc.)
- **`user/settings.json`** — shared user-level Claude defaults (permissions, hook wiring, and the model and effort keys that `scripts/agent_models.py render` keeps equal to the registry)
- **`user/agent-models.json`** — the registry: the one place that names each agent's model and effort per role (interactive session, reviewer, worker, prun worker). Bootstrap syncs the interactive values into the Claude, Codex, and Agy configs; dispatchers read the review and worker values at run time and record what each CLI reports it ran on
- **`scripts/guard.py`** — deployed to `~/.claude/hooks/guard.py` as a PreToolUse hook (compound-`cd` guard, destructive Git/GitHub confirmation, writing-style deny on prose files, session-banner gate)
- **`scripts/session_bootstrap.py`** — deployed to `~/.claude/hooks/session_bootstrap.py` as a SessionStart hook that re-runs bootstrap automatically on every session start, then publishes the session banner
- **`scripts/render_banner.py`** with **`scripts/pack_identity.py`** — renders the seven-line session banner from files on disk. In a consumer it publishes `.agent-config/banner.txt` behind a metadata line (event timestamp, bootstrap `run_id`, completion) that the agent checks before printing it; in a source repo it prints to stdout. Both bootstrap entry points and the hook run it after every refresh attempt.

## Adding to a Project

Paste the bootstrap block from `AGENTS.md` into the top of your project's `AGENTS.md`. The script will:

1. Download the latest `AGENTS.md` into `.agent-config/`.
2. Sparse-clone `skills/` and the shared `.claude/` files into `.agent-config/repo/`.
3. Copy shared commands into the project's `.claude/commands/` (non-destructive).
4. Merge shared keys into the project's `.claude/settings.json` on every run; project-only keys are preserved.
5. Auto-add `.agent-config/` to the project's `.gitignore`.

The copied block downloads the latest shared `bootstrap.ps1` or `bootstrap.sh`
at runtime. Those scripts refresh the consuming repo's root `AGENTS.md` to
match the shared copy. If a project later needs local overrides, put them in
`AGENTS.local.md`.

## Quick Start Prompt

After pasting the bootstrap block into the project's `AGENTS.md`, tell the agent:

```
阅读 AGENTS.md 并执行其中的 bootstrap 脚本。
```

## Validation

This repo includes zero-dependency validation tests for the bootstrap contract, skill layout, Claude/Codex wrappers, and temp-project smoke tests for the bootstrap flow.

Use any Python 3.12 interpreter to run them locally:

```bash
python -B -m unittest discover -s tests -p "test_*.py" -v
```

GitHub Actions runs the same test suite on Ubuntu, Windows, and macOS across Python 3.9-3.13 for every push and pull request.

### Pre-push hook (recommended)

A pre-push hook in `.githooks/pre-push` runs `scripts/pre-push-smoke.sh` when a push includes changes to agent-critical files (`AGENTS.md`, `bootstrap/`, `scripts/`, `skills/`). `pre-push-smoke.sh` validates the **current checkout**: regenerates the per-agent files and diffs against committed versions, then runs `claude -p` / `codex exec` in the repo root and asserts each response lists every skill under `skills/`. This catches regressions in how agents actually load the config — something mechanical tests cannot verify.

Enable it once per clone:

```bash
git config core.hooksPath .githooks
```

Pure doc / test / CI-workflow changes skip the smoke automatically. Use `git push --no-verify` to bypass when needed. Agent calls (`claude -p`, `codex exec`) are skipped gracefully if the corresponding CLI is not installed locally. (The separate `scripts/remote-smoke.sh` tests the published install path — different purpose, used for post-publish verification.)

## Override Rules

Rule-file precedence (most specific wins):

1. `CLAUDE.local.md` / `agents/codex.local.md` — per-agent + project-local. Hand-authored; never touched by bootstrap.
2. `AGENTS.local.md` — cross-agent + project-local. Hand-authored; never touched by bootstrap.
3. `CLAUDE.md` / `agents/codex.md` — per-agent. Generated from `AGENTS.md` by `scripts/generate_agent_configs.py` on every bootstrap.
4. `AGENTS.md` — cross-agent baseline, synced from upstream on every bootstrap.

Other precedence:

- Project-local `skills/<name>/SKILL.md` overrides pack-deployed `.claude/skills/<name>/SKILL.md` and bootstrapped `.agent-config/repo/skills/<name>/SKILL.md` copies of the same skill.
- `.claude/settings.local.json` overrides shared keys in `.claude/settings.json`.
- Environment variable `CLAUDE_CODE_EFFORT_LEVEL` outranks persisted `effortLevel`; see `AGENTS.md` "Configuration Precedence" for the full chain.

See `AGENTS.md` "Configuration Precedence" for full details.

## Codex

Codex is the `/vet` gatekeeper. On the Auto-terminal channel, `implement-review` dispatches it headless through `codex exec` with `-c project_doc_max_bytes=262144`, so the whole composed `AGENTS.md` reaches the reviewer rather than Codex's default first 32 KiB, and with `--ignore-user-config` by default (`CODEX_DISPATCH_ISOLATE_MCP=off` opts out); Terminal-relay, where a person carries the prompt, remains the skill's default channel. The Codex model and effort come from the registry (`user/agent-models.json`), which bootstrap syncs into `~/.codex/config.toml`; the other recommended values (approval policy, service tier, `project_doc_max_bytes`) are in `AGENTS.md` "Environment"; the longer configuration notes live in the `anywhere-agents` docs linked from its "Reference" section. The Codex MCP server route from Claude Code was retired in the 2026-09 rewrite: it had gone unused since the review loop started calling `codex exec` directly.

## Shared Skills

| Skill | Description |
|-------|-------------|
| `brand-logo` | Audit missing repository logos, design coordinated concept boards, extend the approved B family, and deliver editable SVG assets with repository and CI checks. |
| `agent-models` | Show, check, and change the model and effort each agent role runs on (interactive session, reviewer, worker, prun worker) through the one registry, `user/agent-models.json`. Also checks that a setting took effect by reading back what each CLI reports it ran on. |
| `bibref-filler` | Add new external verified citations while keeping curated bibliography files stable, placing machine-added entries in a separate `working.bib`, and leaving visible unresolved notes instead of guessing. |
| `bibref-verify` | Audit existing bibliography entries before submission, keeping `.bib` read-only while checking for fabricated citations, stale venue metadata, and ready-to-paste fix blocks in `REFERENCE-CHECK.md`. |
| `promo-video` | Render a short project demo for X, LinkedIn or a README from real REPL output and HTML scenes, with optional music and narration. For a research explainer, the narration script sets the timing. |
| `promo-poster` | Build a promotional poster image from approved copy, a generated visual and the project's own logo. The author picks a draft from a contact sheet before refinement and `render_check.py` verification. |
| `editable-figure` | Analyze source material, design a concise paper, proposal, or README figure, and deliver native editable PowerPoint objects with publication or web exports. |
| `programmatic-figure` | Draw benchmark comparisons, ablations, and efficiency curves from data with runnable code and the lab palette. |
| `figure-prompt-builder` | Build copy-ready prompts for explanatory figures such as overviews, workflows, mechanisms, timelines, and conceptual illustrations, using a small bundled reference bank when helpful. |
| `implement-review` | Cross-model review loop for staged changes. Bare `/vet` uses Codex, and `/vet agy` uses the newest model of the registry's Agy reviewer family that the Antigravity account lists, or the registry's fallback family when it lists none. Each reviewer model and effort comes from the registry, and the run records what the CLI reports it used. Headless Claude Code remains available. Every automated backend can run tests, experiments, shell commands, and network verification without interactive permission gates. It applies code, paper, and proposal review lenses, categorizes feedback, revises, and iterates. |
| `ci-mockup-figure` | Build interactive HTML mockups of systems, methodological flowcharts, dashboards, and timelines, then capture as space-efficient figures for papers and proposals. |
| `my-router` | Context-aware dispatcher that detects work type (papers, proposals, code, figures, citations, admin) and routes to the right domain skill. Works as the inner decision loop within superpowers' execution phase. |
| `readme-polish` | Audit and rewrite a GitHub README using modern 2025-2026 patterns — centered header, badges, hero image, GitHub alert callouts, emoji feature bullets, collapsibles, Mermaid diagrams, tables over dense prose. Produces a README that survives a 10-second skim and a deep dive. |
| `prun` | Parallel delegation fan-out. The coordinating session decomposes a task into independent units that run in parallel on Agy workers, never on the coordinator or on Claude subagents, then gathers results, reviews each diff, and integrates. A unit runs on a Codex worker only when the user names Codex for it. Unit count follows the dependency graph rather than a small fixed cap. Code-writing units run in a throwaway clone with its remote removed, so workers cannot commit or push to the real repo. |

## Skill Usage

After bootstrap, mention the skill name directly in the prompt. In Claude Code, the matching pointer command under `.claude/commands/` provides the same entry point. Each skill's `SKILL.md` contains full usage instructions and examples.

The personal `mac-storage-audit` skill lives at `reference-skills/mac-storage-audit/SKILL.md` and is invoked by path inside agent-config. It is excluded from shared bootstrap deployment.

## Structure

```
AGENTS.md                          # Shared agent config (entry point)
CLAUDE.md                          # Generated from AGENTS.md for Claude Code
agents/codex.md                    # Generated from AGENTS.md for Codex
ONBOARDING.md                      # Maintainer one-page index (agent-config + anywhere-agents workflow)
bootstrap/
  bootstrap.ps1                    # Windows bootstrap logic
  bootstrap.sh                     # Unix bootstrap logic
skills/                            # Shared skills (bootstrapped to all projects)
  agent-models/
    SKILL.md                       # Show, check, and change each agent's model and effort (the registry)
    agents/openai.yaml             # Codex wrapper
  bibref-filler/
    SKILL.md                       # Skill definition
    agents/openai.yaml             # Codex wrapper
    assets/working.bib             # Starter template for machine-added entries
    references/citation-rules.md   # Density, placement, and storage guidance
    scripts/check_cite_keys.py     # Local cite-key validation helper
  bibref-verify/
    SKILL.md                       # Skill definition
    agents/openai.yaml             # Codex wrapper
    scripts/verify-bib-s2.py       # S2 cross-verification helper
  ci-mockup-figure/
    SKILL.md                       # Skill definition
    agents/openai.yaml             # Codex wrapper
  editable-figure/
    SKILL.md                       # Analyze, design, and build editable figures
    agents/openai.yaml             # Codex wrapper
    references/                    # Document contexts, native authoring, iteration example
    scripts/render_powerpoint.ps1 # Native single-figure PNG/PDF export
  figure-prompt-builder/
    SKILL.md                       # Skill definition
    agents/openai.yaml             # Codex wrapper
    assets/reference-bank/         # Portable donor figures bundled with the skill
    references/                    # figure-archetypes, reference-bank, prompt-design, tool-selection, external-handoff
    scripts/init_figure_spec.py    # Figure brief scaffold helper
  implement-review/
    SKILL.md                       # Skill definition
    agents/openai.yaml             # Codex wrapper
    references/review-lenses.md    # Framework-grounded review criteria (Google, NeurIPS, NSF, NIH)
  my-router/
    SKILL.md                       # Context-aware dispatcher for academic tasks
    agents/openai.yaml             # Codex wrapper
    references/routing-table.md    # Quick-reference routing table and lens selection
  promo-poster/
    SKILL.md                       # Make a promotional poster image from HTML, drafts first
    agents/openai.yaml             # Codex wrapper
    assets/                        # Briefs for the first drafts and the refinement
    references/math-visuals.md     # Six mathematical objects, their constructions and checks
    scripts/                       # site_probe, render_check, contact_sheet
  promo-video/
    SKILL.md                       # Make a demo or promo video from real output, by script
    agents/openai.yaml             # Codex wrapper
    assets/                        # Scene engine template and the agentpile worked example
    references/explainer.md        # Rules for a narrated explainer
    scripts/                       # capture_repl, render, music, narrate, plan_timing, mix
  prun/
    SKILL.md                       # Skill definition
    agents/openai.yaml             # Codex wrapper
    scripts/                       # dispatch-task-agy.py; gather, monitor (.sh + .ps1); state recovery
  readme-polish/
    SKILL.md                       # Audit + rewrite a GitHub README with modern patterns
    agents/openai.yaml             # Codex wrapper
    references/patterns.md         # Copyable snippets for every modern pattern
    references/checklist.md        # Pre-publish audit grid
reference-skills/                  # Domain and personal skills (not bootstrapped)
  condense-cv/                     # CV preparation
  cs-meta-review/                  # Area chair meta-review
  cs-paper-review/                 # Peer review of CS papers
  deck-assembler/                  # Slide deck assembly
  mac-storage-audit/               # Personal Mac storage audit (agent-config only)
  nsf-bibref-filler/               # NSF-specific citation filling
  nsf-figure-builder/              # NSF-specific figure building
  nsf-proposal-composer/           # NSF proposal section drafting
  nsf-proposal-guardrail/          # NSF compliance checking
  nsf-thrust-refiner/              # NSF thrust polishing
  paper-to-beamer/                 # Paper to Beamer slides
  profile-intro-slides/            # Intro/profile presentations
  usc-reimbursement/               # Travel/expense claims
figure-references/                 # Reusable reference figures organized by visual job
  index.md                         # Annotated index with role, density, and trait labels
scripts/
  guard.py                         # PreToolUse hook: compound cd, destructive git/gh, writing-style, banner gates
  session_bootstrap.py             # SessionStart hook: runs bootstrap, then renders the banner
  render_banner.py                 # Session banner: fields from disk, report with freshness metadata
  pack_identity.py                 # Read-only pack gap/update counts for the banner (item 7)
  statusline.py                    # Compact Claude + Codex + primary Agy Gemini quota row
  agent-quota.py                   # Expanded three-agent / four-pool quota readout + Agy refresh
  agent_models.py                  # Registry resolver: resolve, render, sync, scan, and `actual` (what a CLI really ran on)
  generate_agent_configs.py        # Generator: AGENTS.md -> CLAUDE.md + agents/codex.md
user/
  settings.json                    # User-level Claude Code settings (permissions, hooks, rendered model and effort keys)
  agent-models.json                # Registry of each agent's model and effort per role
tests/                             # Validation tests (run in CI on Ubuntu, Windows, macOS)
  test_repo.py                     # Bootstrap contract, skill layout, smoke tests
  test_bibref_filler.py            # Cite-key validation script tests
  test_figure_prompt_builder.py    # Figure spec scaffold script tests
  test_guard.py                    # Guard hook tests
  test_session_bootstrap.py        # SessionStart hook tests, including the banner lifecycle
  test_render_banner.py            # Banner renderer, report contract, pack identity tests
  test_bootstrap_size.py           # Byte ceilings for AGENTS.md and the generated files
  test_generator.py                # AGENTS.md -> per-agent generator tests
  test_agent_models.py             # Registry resolver tests and the no-literal drift guard
anywhere-agents.md                 # Two-repo relationship, "what gets copied" table, release workflow
pack-architecture.md               # Pack composition architecture and release trajectory
vision.md                          # Ecosystem vision and parked design ideas
docs/
  migrations.md                    # Bootstrap-cache seed refresh + ac to aa upstream switch runbooks
  claude-code-tips.md              # Workflows and best practices
  claude-code-reference.md         # Keyboard shortcuts, slash commands, vim mode
  claude-code-extras.md            # Buddy/companion, plugins
  writing-harness-map.md           # Component locations, placement of new rules and checks, open follow-ups
  writing-harness-handoff.md       # Handoff for drafting papers and proposals in the maintainer's voice with agent-style
.claude/commands/                  # Claude Code pointer commands for shared skills
  agent-models.md
  bibref-filler.md
  bibref-verify.md
  ci-mockup-figure.md
  editable-figure.md
  figure-prompt-builder.md
  implement-review.md
  my-router.md
  promo-poster.md
  promo-video.md
  prun.md
  readme-polish.md
.claude/settings.json              # Shared Claude project defaults (permissions, attribution, etc.)
user/settings.json                 # Shared user-level defaults (permissions, hooks, rendered model and effort keys)
```
