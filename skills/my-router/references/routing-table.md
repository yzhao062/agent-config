# Routing table

## Source skills

| Skill | Requested work | Scope and handoff |
|---|---|---|
| `implement-review` | `/vet`, review a plan, staged changes or a diff, 审方案, 审暂存改动 | “Review this” with staged changes qualifies. Review a plan before staging. Follow the skill for lens and reviewer selection. Give a requested one-shot opinion directly. Peer review, panel scoring, author replies and intake are separate tasks. |
| `programmatic-figure` | Plot measured results, CSV comparisons, ablations, heatmaps, 消融曲线 | Deliver the plot with runnable code. Even Figure 1 can be a data plot. In a mixed figure, this skill owns the measured panel. |
| `editable-figure` | Create or simplify a native PowerPoint schematic, editable overview or mechanism figure, 可编辑图, 用 PPT 画图 | Prefer this for an editable explanatory figure inside a paper, proposal or README. Route a full deck to its presentation workflow. Check desktop PowerPoint before a build. If unavailable, explain the limit and offer a mockup only if useful. Never silently replace the requested PPTX. |
| `ci-mockup-figure` | HTML mockup, interactive dashboard, screenshot, Gantt, TikZ or skia-canvas diagram, arrow routing, 系统示意图截图 | Match the requested capture or diagram format. A working application has a different deliverable. |
| `readme-polish` | README layout, audit, structure, badges, hero, README 排版 | Use the installed writing workflow for prose. Combine both for a rewrite with layout changes. |
| `agent-models` | Check or change an agent role's model or effort, verify settings, investigate `MODEL-MISMATCH`, or wire a model launcher | Run `show` and `doctor` before answering, and `verify` for actual runs. Never rely on memory. Questions about an experimental baseline belong with the experiment. |
| `prun` | Broad research, independent checks, batch edits or repeated work across sources, 批量核对 | The primary launches authorized workers alongside the domain workflow. Simple items can form a large batch. Honor requests to work alone. |
| `bibref-filler` | Add citations or strengthen support for an existing claim, 补引用 | Prefer an applicable local variant. Keep curated bibliographies stable. |
| `bibref-verify` | Check existing bibliography records for fake entries or stale metadata, 查假引用 | Audit the bibliography read-only. A study of who cites a paper belongs to a bibliometrics workflow. |
| `figure-prompt-builder` | Draft a prompt for an explanatory overview, workflow or architecture, 画图提示词 | Return the prompt when requested. For a rendered figure, select a workflow that delivers the requested file. |
| `brand-logo` | Audit missing logos or design a family of repository marks, 成套 logo | Keep logo work separate from README layout. |
| `promo-poster` | Make a launch, recruitment or social poster, 宣传海报 | A conference research poster belongs to a poster workflow. |
| `promo-video` | Produce a project demo, launch video or research explainer, 演示视频 | Preserve the requested medium. Slides and single images have separate workflows. |

## Overlapping requests

For paper and proposal explanatory figures, including overviews (总览图, 图 1), read `editable-figure/references/gallery/index.md` through skill lookup even for a local variant or prompt-only work. Apply the gallery's required preference-first protocol for Yue Zhao. For other authors, confirm their own preferences. Inspect relevant images and feedback, map confirmed choices into the brief and compare the result with them. Keep requested SVG, screenshot, TikZ and prompt-only formats. Reading the gallery does not require PowerPoint.

When installed, `polish` handles human-facing drafting and revision once, including prose in a larger workflow. Distinguish a request to measure voice from a rewrite. Compare descriptions by the requested outcome. Checking an existing bibliography, adding support to a claim and finding who cites a paper need different evidence. An author replying to reviewer comments needs a response workflow. Downloading review materials alone never starts a review.

## Reference skills

These are templates under `reference-skills/`. Check for a project installation before use. If the selected template is missing, identify it and point to the [reference directory](https://github.com/yzhao062/agent-config/tree/main/reference-skills/) for copying.

| Skill | Use when available |
|---|---|
| `nsf-proposal-guardrail` | Check requirements or compliance against a solicitation. A grant of file access is unrelated. |
| `nsf-thrust-refiner` | Deepen the technical content of an existing NSF aim or thrust. For wording alone use the writing route. |
| `nsf-bibref-filler` | Add or strengthen citations in an NSF proposal. |
| `nsf-figure-builder` | Prepare a proposal-specific figure prompt when that output fits. |
| `cs-paper-review` | Write a peer review as a reviewer, 给论文写审稿意见. |
| `cs-meta-review` | Synthesize an area chair or editor decision, 写元审稿意见. |
| `paper-to-beamer` | Convert a paper into a Beamer talk. Preserve a local deck pipeline or another requested format. |
| `deck-assembler` | Merge existing Beamer decks. |
| `profile-intro-slides` | Prepare a speaker or lab introduction. |
| `condense-cv` | Shorten an academic CV, 精简简历. “Resume training” is a code task. |
| `usc-reimbursement` | Prepare a travel or expense claim, 报销. |
| `mac-storage-audit` | Inspect storage usage on the maintainer's Mac, invoked by explicit path in this repository. |

## Optional skills

Use installed descriptions for specialist work such as `venue-review-panel` for multi-reviewer venue scoring and `rebuttal-playbook` for author responses. On its own, `author-voice` measures a draft or provides exemplars. For paper or proposal sections, `polish` calls it during revision. Where only `author-voice` is installed, follow its instructions for drafting without `polish`.
