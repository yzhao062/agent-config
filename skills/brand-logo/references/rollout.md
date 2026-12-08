# Repository rollout

Read target repo rules. Inspect status, remote, branch, assets, README variants, and docs configuration. Reuse a suitable clean checkout or isolate the change; never overwrite unrelated edits or assume a local folder has the correct remote.

Prefer an existing asset location; `docs/assets/brand/` is the previous family's convention. Preserve old marks unless replacement was requested. Add dark-aware README references without rewriting prose or breaking headings/anchors. Check translated READMEs and docs navigation when in scope. Match the actual header background, which may differ from the page body.

Resolve links against their destination. PyPI/npm README reuse may require absolute raw URLs or an existing build transformation. Inspect that pipeline before editing generated copies. Include font licenses with outlined wordmarks.

Run checks relevant to the changed files: Markdown lint, image/link checks, generated-file parity, and strict docs builds where configured. Render light/dark results. Avoid duplicate blank lines around inserted HTML: the first rollout caused an MD012 failure that local lint would have caught.

Before publishing, show the board and concrete diff with repos, files, branches, and validation. Follow current authorization and git rules: show exact commit/push commands and request approval when required. This skill grants no publishing permission. Stage only intended files.

After an authorized push, compare remote SHA with the intended commit and inspect all relevant CI runs for that SHA. An older green run does not count. Diagnose content regressions versus runner/dependency drift from logs; fix causes without weakening gates. The previous rollout hit missing Python 3.9 on a changed Ubuntu runner, requiring only compatible runners for affected matrix entries. Verify current availability rather than copying that historical fix blindly.

When asked to keep watching, use a thread automation if available or bounded active monitoring. Keep unchanged pending states quiet when requested. Notify completion only when all target commits pass, and stop monitoring then. Report actionable blockers. Save commit/run links and distinguish CI success from separately hosted site deployment.
