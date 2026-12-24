# agent-config and anywhere-agents: how the two repos relate

This document explains how the **private daily-driver (`yzhao062/agent-config`)** and the **public release (`yzhao062/anywhere-agents`)** fit together. If you are reading this inside `agent-config`, it is the canonical source. If you are looking for the release plan itself, see [`docs/specs/open-source-framework.md`](docs/specs/open-source-framework.md).

## The two-repo split

| Repo | Role | Visibility | What lives here |
|------|------|------------|-----------------|
| `yzhao062/agent-config` | **Canonical source + personal daily driver** | Private | Full working config: USC-specific content, `reference-skills/` (NSF thrust refiner, USC reimbursement, CS paper review, etc.), `figure-references/`, in-progress specs, `docs/superpowers/`, and every skill the author uses across research projects. |
| `yzhao062/anywhere-agents` | **Sanitized public release** | Public | Only what a stranger can fork and use: clean `AGENTS.md`, eight shared skills (`implement-review`, `my-router`, `ci-mockup-figure`, `readme-polish`, `prun`, `editable-figure`, `programmatic-figure`, `agent-models`), bootstrap scripts, guard hook, settings, tests, CI. Includes the maintainer-selected figure preferences and locators described in the `skills/editable-figure/` row below; research-specific reference skills remain excluded. |

**Shorthand**: `ac` = `agent-config`, `aa` = `anywhere-agents`. Both forms appear interchangeably in maintainer prompts and the private docs under `docs/`; the full names are used in public-facing text and commit messages.

The two repos are **not linked as submodules or forks**. Keeping them independent is the primary defense against accidental personal leaks into the public release.

## Why two repos instead of one

Earlier drafts considered a single repo with public and private directories, or a single public repo with a sanitization script. Both were rejected:

- **Single repo with public/private subdirs** — one accidental `git add -A` and private content is public. The blast radius of a mistake is too high.
- **Single public repo + sanitization script** — the sanitization script would have to run reliably on every push. One false negative and USC/collaborator identifiers leak.

A separate public repo provides **physical isolation**. Private content cannot leak into public without an explicit copy step.

## Canonical source rule

Shared components have a direction of travel that depends on which surface is changing. See `ONBOARDING.md` § "Direction of travel" for the governing policy.

- **Shared-core code** (hooks, bootstrap scripts, workflows, shared-contract tests; see `scripts/check-parity.sh` for the exact STRICT list) is maintained `ac`-first and mirrored to `aa` under STRICT byte parity. Update both working trees in the same task. Keep personal settings and recovery files in `ac`. Update the bundled composer copies in `aa`, run both test suites and `scripts/check-parity.sh`, and include both targets in the approval request. After the approved pushes, verify both remote heads and refresh active local consumers from their configured upstream. Check each fresh bootstrap report and cached revision.
- **Shared skills** (`skills/{implement-review, ci-mockup-figure, readme-polish, prun, editable-figure, programmatic-figure}`) are also STRICT byte-identical, but the direction is no longer strictly `ac`-first. Feature work has landed `aa`-first and then synced back to `ac`: the `implement-review` Auto-terminal channel plus the Claude and Copilot reviewer backends are the worked example, built in `aa` and then resynced into `ac`. Either repo may originate the change. Restore byte parity in the same task.
- **aa-only surfaces** (pack composer, CLI, packaging, rule-pack manifest, composer-side templates) land in `aa` first with no `ac` mirror; `ac` carries only the maintainer-internal docs that never sanitize.
- **External PRs** to `aa` against shared-core or a shared skill are merged in `aa`, then backported to `ac` in the same task so STRICT stays green.

"Backport" means a human-supervised copy; there is no git remote push between the repos.

## What gets copied to the public repo, what does not

| In `agent-config` | Copied to `anywhere-agents`? | Notes |
|-------------------|------------------------------|-------|
| `AGENTS.md` | Yes, byte for byte (STRICT) | One shared baseline since the 2026-09 rewrite (`docs/followups/2026-09-17-agents-md-diet.md`). Nothing personal is left to strip: the profile, Overleaf rules, and submodule workflow live in the `agent-pack` packs, and the maintainer lines an `ac` session needs (preferred interpreter, PyCharm default, the `ONBOARDING.md` pointer) live in `ac/AGENTS.local.md`, which bootstrap never touches. The file carries no `<!-- agent:claude -->` / `<!-- agent:codex -->` blocks; the generator still supports them, and a new one needs a reason recorded in `docs/agents-md.md`. |
| `ONBOARDING.md` | No | Private maintainer index for the side-by-side `agent-config` and `anywhere-agents` workflow; contains local-path assumptions, Spark SSH alias, and release-maintainer guidance. Do not copy to public. |
| `CLAUDE.md`, `agents/codex.md` | Yes, as derived artifacts | Generated by `scripts/generate_agent_configs.py` from `AGENTS.md`. After copying the shared `AGENTS.md` unchanged into `anywhere-agents`, run the generator locally to refresh these two files before commit. Bootstrap re-runs the generator on every consumer session. |
| `bootstrap/bootstrap.sh`, `bootstrap/bootstrap.ps1` | Yes, as-is | Byte-identical STRICT mirrors since the ac/bootstrap copy was re-synced to the canonical composer-aware version. Keep the generator invocation, `session_bootstrap.py` deploy block, and ac-to-aa migration block intact. |
| `scripts/guard.py` | Yes, as-is | Already generic. |
| `scripts/generate_agent_configs.py` | Yes, as-is | Central → per-agent generator. Already generic. |
| `scripts/session_bootstrap.py` | Yes, as-is | SessionStart hook that enforces bootstrap without user typing. Already generic. |
| `scripts/render_banner.py`, `scripts/pack_identity.py` | Yes, as-is (STRICT) | Session banner renderer and its read-only pack-identity helper. Both entry points and the hook run them from the sparse clone, and the `aa` wheel vendors the pair beside the composer (aa-internal STRICT) so the `anywhere-agents` command renders the same calculation after its heal pass. |
| `scripts/agent_models.py`, `user/agent-models.json` | Yes, as-is | The registry that names each agent's model and effort per role, and its resolver (resolve, render, sync, scan, `actual`). Dispatchers and bootstrap read it, so no other file names a model or effort. The values are the maintainer's own choice and ship in the public repo on purpose; a fork changes them with the `agent-models` skill. |
| `scripts/check-parity.sh` | Yes, as-is | Maintainer-only release gate. It exists in both repos and is byte-identical under STRICT so the check can run from either clone. It compares the side-by-side `agent-config` and `anywhere-agents` roots and is invoked by `anywhere-agents/RELEASING.md` pre-release check 5. |
| `skills/implement-review/` | Yes, as-is | The signature skill. The Auto-terminal channel plus the Claude and Copilot reviewer backends (aa v0.7.x) landed `aa`-first; `ac` has been resynced so the tree is byte-identical again. Direction is now "either side may originate, byte parity in the same task" per the Canonical source rule above. |
| `skills/my-router/` | Shared procedure, separate tables | Keep `SKILL.md` and `agents/openai.yaml` byte-identical. Each `references/routing-table.md` indexes its own source skills. Only the personal table lists reference templates. Sync the public tree to the wheel. |
| `skills/editable-figure/` | Yes, as-is | Editable PowerPoint figure workflow for papers, proposals, and READMEs. STRICT byte-identical. It names the maintainer's own papers as the default palette source and their own awarded proposals as style exemplars, with locators into `NSF-Proposal-Template-Yue` and `internal-writing`. **Those locators are a deliberate maintainer decision, not a leak.** The preference is the content: the palette is the maintainer's, and a consumer without the referenced proposals simply has no locator to open, which the file already says. A sanitized public variant was built and then reverted, because it bought nothing and cost a permanent BY-DESIGN split plus a manual re-sanitization before every release. Leave the locators alone during the leak sweep; classify them as category (a), intentional. On 2026-09-25 the maintainer also authorized the bundled overview-figure gallery, including copied paper and awarded-proposal artwork, for this public mirror. Preserve each asset's recorded attribution and license. |
| `skills/programmatic-figure/` | Yes, as-is | Code-built scientific plots. The source tree, default core pack, command pointer, and wheel mirror follow the editable-figure setup. |
| `skills/agent-models/` | Yes, as-is | Show, check, and change the model and effort of every agent role through the registry. STRICT byte-identical, and included in the `aa-core-skills` pack. It names no model or effort, so there is nothing to sanitize, and the registry it points at ships as written. The wheel-bundled composer mirror carries the tree and its pointer, and `scripts/check-parity.sh` gates both. |
| `skills/bibref-filler/` | No | Research-specific (BibTeX / LaTeX citation workflow). |
| `skills/figure-prompt-builder/` | No | Research-specific (figure prompts for papers). |
| `skills/ci-mockup-figure/` | Yes, as-is | Generally useful (HTML mockups → PNG via headless Chrome, TikZ/skia for abstract diagrams). Skill text mentions NSF/NIH/DOE as example domains, which is generic enough to keep. |
| `skills/readme-polish/` | Yes, as-is | Generally useful (modern GitHub README patterns). No personal or institutional content. |
| `reference-skills/` | No | Entirely domain-specific (NSF, NIH, USC). |
| `figure-references/` | No | Personal asset gallery. |
| `docs/` (internal: specs, superpowers, Review-*.md if any) | No | Internal specs stay private. |
| `docs/hero.html`, `docs/hero.png`, `docs/avatar.jpg` | Only in public | These are public README assets authored in `anywhere-agents` directly. They do not exist in `agent-config`. |
| `.readthedocs.yaml`, `mkdocs.yml`, `docs/requirements.txt`, `docs/*.md`, `docs/stylesheets/` | Only in public | Read the Docs + MkDocs Material site source, authored directly in `anywhere-agents`. Skill pages use `mkdocs-include-markdown-plugin` to pull from `skills/<name>/SKILL.md` so the skill source-of-truth stays in one place. |
| `Review-*.md` (e.g., `Review-Codex.md`, `Review-Antigravity.md`, `Review-Claude-Code.md`) | No | Per-reviewer scratch files for review rounds; each reviewer self-names via the `implement-review` skill. |
| `.claude/commands/` | Only for shipped skills | `implement-review.md`, `my-router.md`, `ci-mockup-figure.md`, `readme-polish.md`, `prun.md`, `editable-figure.md`, `programmatic-figure.md`, `agent-models.md`. Since aa v0.4.0 these pointers are **pack-emitted** via `kind: skill` dispatch (see `bootstrap/packs.yaml` `aa-core-skills` entry; `prun.md` joined the pack in v0.7.7); they remain in both source trees for the PyYAML-missing fallback path but have **dropped from `scripts/check-parity.sh` STRICT**. Content still identical in practice; strict byte-identity is no longer enforced. |
| `.claude/settings.json` | Yes, sanitized | Already generic in `agent-config`. |
| `user/settings.json` | Yes, sanitized | Strip `additionalDirectories` (contains user-specific paths). Keep permissions, hook wiring (both `PreToolUse` guard and `SessionStart` bootstrap hook), and the model and effort keys, which `scripts/agent_models.py render` rewrites from `user/agent-models.json`. |
| `tests/` | Yes, with edits | Remove tests for unshipped skills. Update `test_repo.py` to assert the eight-skill shipped set and correct URLs. |
| `.github/workflows/` | Partial | `real-agent-smoke.yml` and `validate.yml` mirror byte-identically (STRICT in `scripts/check-parity.sh`). `docs-strict-build.yml` is `anywhere-agents`-only (RTD MkDocs strict-build gate; `agent-config` does not host RTD). `package-smoke.yml` is `anywhere-agents`-only (published PyPI/npm package verification; no `agent-config` counterpart). |

## Package and documentation assets

Beyond the shared bootstrap and skills, two sets of artifacts live only in `anywhere-agents`:

- **CLI packages** (PyPI `anywhere-agents`, npm `anywhere-agents`). Source lives inside the public repo at `anywhere-agents/packages/pypi/` and `anywhere-agents/packages/npm/` so that checking out a repo tag fully reproduces the published packages. The PyPI package owns the Python CLI, pack-management helpers, and the wheel-bundled composer under `anywhere_agents/composer/`; the no-argument bootstrap path still fetches and runs the shell bootstrap. The npm package remains a lightweight wrapper for bootstrap and pack-command delegation. Version stream: **one version for the repo and both packages**; bump all three in the same commit, tag that commit, then publish.
- **README assets** (`docs/hero.html`, `docs/hero.png`, `docs/avatar.jpg`, and any future derivatives). These are authored directly in the public repo. The vendored avatar (`docs/avatar.jpg`) is a one-time local copy of the personal-site headshot; if the source website changes, the avatar here does not.
- **Read the Docs site source** (`.readthedocs.yaml`, `mkdocs.yml`, `docs/requirements.txt`, `docs/index.md`, `docs/install.md`, `docs/skills/`, `docs/agents-md.md`, `docs/faq.md`, `docs/changelog.md`, `docs/stylesheets/extra.css`). MkDocs + Material with a custom USC cardinal palette, published at [anywhere-agents.readthedocs.io](https://anywhere-agents.readthedocs.io/). Authored directly in the public repo; per-skill pages use `mkdocs-include-markdown-plugin` to pull from `skills/<name>/SKILL.md` so the skill source-of-truth stays in one place.

## Release workflow

When cutting a new `anywhere-agents` release:

1. **Audit `agent-config` changes** since the last public release. Look at commits touching shared components: bootstrap, the shared skills, guard, settings, `AGENTS.md` common sections.
2. **Apply relevant changes to `anywhere-agents`**. Manual copy + sanitization, following the "what gets copied" table.
3. **Run the leak sweep** in the `anywhere-agents` checkout:
   ```bash
   grep -rEi "yuezh|yzhao010|USC|miniforge3|py312|Overleaf" \
     --include="*.md" --include="*.py" --include="*.json" --include="*.yml" \
     --include="*.yaml" --include="*.sh" --include="*.ps1" \
     C:/Users/yuezh/PycharmProjects/anywhere-agents
   ```
   Classify each hit as (a) intentional public claim (e.g., "USC" in the maintainer credential), (b) hyphenation example (`co-PI`), (c) leak — must fix. Fix all (c).
4. **Run the generator locally** after copying the shared `AGENTS.md` unchanged: `python scripts/generate_agent_configs.py --root .`. This refreshes `CLAUDE.md` and `agents/codex.md` so the committed artifacts match the committed `AGENTS.md`. Tests fail if they drift, and `tests/test_bootstrap_size.py` fails if any of the three files grows past its ceiling.
5. **Run tests locally** on the `anywhere-agents` checkout (`python -B -m unittest discover -s tests`) and verify the bootstrap smoke tests pass. Also run `python -m mkdocs build --strict --clean` to verify the Read the Docs site builds with no broken links (this catches include-link regressions before they reach RTD).
6. **Run the pre-tag real-agent smoke** on the release-candidate checkout: `bash scripts/pre-push-smoke.sh`. This script validates the commit you are about to tag — regenerates `CLAUDE.md` / `agents/codex.md` and diffs against committed versions, then runs `claude -p` and `codex exec` in the repo root and asserts each response lists every skill under `skills/`. Unlike `scripts/remote-smoke.sh` (which validates the published package), `pre-push-smoke.sh` gates the candidate. CLIs are optional — missing agents are skipped gracefully. The pre-push git hook already runs this automatically on affected pushes (enable with `git config core.hooksPath .githooks`); this explicit pre-tag run catches the case where hook was bypassed. On the DGX release-gate box via SSH: `ssh spark 'bash -s' < scripts/pre-push-smoke.sh` (see [`docs/dgx-spark-setup.md`](docs/dgx-spark-setup.md) sections 8 and 17 for the canonical SSH alias setup). CI runs `.github/workflows/real-agent-smoke.yml` on release publish and manual dispatch as a complementary check.
7. **Regenerate the hero image** if any claim or panel content changed: edit `docs/hero.html`, run
   ```bash
   "C:/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --disable-gpu \
     --hide-scrollbars --window-size=1480,960 --force-device-scale-factor=2 \
     --screenshot="C:/Users/yuezh/PycharmProjects/anywhere-agents/docs/hero.png" \
     "file:///C:/Users/yuezh/PycharmProjects/anywhere-agents/docs/hero.html"
   ```
8. **Update CHANGELOG** _before_ the release commit so it ships with the version it describes. Update `[Unreleased]` → new version header with today's date. Update compare-link references.
9. **Review via `implement-review`** — run a Codex review on the staged cross-repo diff before committing. Treat this as a hard release gate.
10. **Bump and test package versions** if the release includes CLI changes or the user-facing install flow changed:
    - Bump `anywhere-agents/packages/pypi/pyproject.toml` AND `packages/pypi/anywhere_agents/__init__.py` (the CLI reads `__version__` from `__init__.py` at runtime — no other version string to touch).
    - Bump `anywhere-agents/packages/npm/package.json` (the Node CLI reads `version` from `package.json` at runtime — no other version string to touch).
    - Test both locally: `python -m build packages/pypi/ --outdir /tmp/pypi-dist && pip install /tmp/pypi-dist/*.whl` then `anywhere-agents --version` and `--dry-run`; `node packages/npm/bin/anywhere-agents.js --version` and `--dry-run`.
11. **Commit and push** `anywhere-agents` (and any paired change to `agent-config`).
12. **Tag** the release commit (`git tag -a v<X.Y.Z> -m "..."; git push origin v<X.Y.Z>`). The tag must point at the same commit that contains the package source bumps, so checking out the tag reproduces exactly what is on PyPI/npm.
13. **Publish packages.** Since v0.7.0 this is automatic: creating the GitHub release on the tag (`gh release create v<X.Y.Z> --target main`) fires `.github/workflows/publish.yml`, which uploads to PyPI and npm via OIDC Trusted Publishing (no local token). Wait for `Validate` to be green on the release commit, create the release, then poll the workflow and confirm both registries serve the new version and the CLI runs end-to-end from a fresh install. **Fallback** (only when the workflow or OIDC is unavailable): build and upload manually from the tagged checkout in order: PyPI first (`cd packages/pypi && python -m build && twine upload dist/*`), then npm (`cd packages/npm && npm publish --access public`).

## What this document is not

- It is not the release plan. The release plan lives at [`docs/specs/open-source-framework.md`](docs/specs/open-source-framework.md).
- It is not user-facing documentation. `anywhere-agents/README.md` and `anywhere-agents/CONTRIBUTING.md` cover user-facing content.
- It is not a substitute for the leak sweep. Read it before every release; the sweep is still mandatory.

## When this document should be updated

- Add a new shared component (skill, hook, workflow) → update the "what gets copied" table.
- Change the release workflow steps → update the workflow section.
- Decide to converge into one repo, or split further → rewrite this doc first; the change is architectural.
