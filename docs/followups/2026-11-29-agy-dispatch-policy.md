# Agy dispatches under the 2026-11 Antigravity quota and policy rules (2026-11-29)

Analysis: 2026-11-28. Decision: 2026-11-29. Machine: the maintainer's Mac. Repository: agent-config at HEAD `8ffd22b` (anywhere-agents carries byte-identical dispatcher scripts). The conclusion below passed four `/vet` rounds (Codex, Agy, and Grok in rounds 1 to 3; Codex and Grok in round 4, both PASS).

## Update (2026-11-30): Google's revised terms permit this use

Conclusion 3 no longer holds. The [Antigravity Additional Terms](https://antigravity.google/terms), section 6, and the [FAQ](https://antigravity.google/docs/faq), both fetched on 2026-11-30, now name this pattern as permitted; neither page gives a revision date. Terms, verbatim: "running the unmodified Antigravity harness through its supported interfaces—such as wrapping it with a third-party UI (e.g., via agent client protocol), calling it as a tool or subagent from another harness, using the Antigravity CLI in headless mode, or configuring it through supported customization and extension mechanisms (such as custom agents, MCP servers, skills, rules, hooks, plugins, or supported prompt extensions)—is permitted." The FAQ answers "Can I use Antigravity CLI headless mode from another harness or share accounts?" with "Yes, running the unmodified Antigravity CLI in headless mode (agy -p)—including calling it as a tool or subagent from another harness—is permitted under our Terms of Service."

`/vet` and `prun` run the unmodified `agy` CLI in headless mode, called from Claude Code as a reviewer or worker (E2). The same section still gives three examples of prohibited use, without limiting it to them: using Antigravity entitlements or credentials such as OAuth tokens directly within third-party software outside the official runtime; modifying or bypassing the runtime, or repurposing the harness as "a raw model proxy for an external agent loop or inference backend"; and "sharing, pooling, or reselling individual entitlements across multiple users". The dispatchers never handle the tokens and launch the official binary without modifying or bypassing it. agy runs its own agent loop with its own tools and writes the review or the unit's result itself, so it is not serving as a raw model for Claude's loop. The entitlement belongs to the maintainer alone.

The terms now also bound the penalty: "Violations may result in suspension of your Antigravity access with an appeal path for re-enablement. This will have no impact on your broader Google account." All of E5, including the #1493 reply (2026-11-12) and the earlier FAQ wording, predates this text. Conclusions 1 and 2 and the decision are unchanged.

## Question

A post circulating on 2026-11-28 says that from Antigravity CLI 1.5.17, Google draws Gemini subscription quota at 4x for three kinds of use: (1) local reverse proxies such as Magpie or CLIProxyAPI that expose a Google AI Pro subscription as an API to third-party clients; (2) Claude Code, Cursor, or Cline running Gemini 4 Neon with a custom system prompt and tool chain; (3) `agy --agent` loading a custom `agent.md`. The maintainer asked whether our way of running Agy would be considered a reverse proxy, and what the conclusion is.

## Conclusion

1. **Architecture.** Our `/vet` and `prun` dispatchers are not a reverse proxy. Each starts the official `agy` binary as a local subprocess, writes one user message to its stdin, and reads the reply from a pipe. The dispatchers expose no client-facing API and extract no OAuth tokens; the only listeners are the localhost ports agy opens for its own language server, recorded in each run's `agy.log` (E2).
2. **Quota rate.** We expect the default-agent rate. Google's stated rule puts the higher rate on conversations run by custom agents (E1), and our launches select none (E2, E3). Every retained classified log for agy 1.5.17 through 1.5.20 records `agentScript=false` (E4). We did not measure the quota these runs drew. A reviewed repository or work directory that supplies custom agents could still bring a conversation under the higher rate (see "Paths to the higher rate"). The quota rule gives no reason to change the dispatchers or downgrade agy.
3. **Policy (superseded on 2026-11-30; see Update).** On a consumer login, this use is not permitted. Google supports running `agy -p` from the user's own deterministic scripts, git hooks, or CI on one account. Its FAQ says that wrapping `agy` inside third-party coding agents or applications is not supported on consumer plans. A Google collaborator's reply on #1493 draws the line: having "another agent, autonomous loop, or background task queue generate prompts and drive agy acp or agy -p programmatically is not permitted on consumer OAuth", whether the wrapper extracts the token or only spawns the official binary, with no carve-out for personal or single-account use (E5). Our dispatch scripts are our own and use the stream-json form Google documents for scripts, but a Claude Code session writes the prompt each one sends and consumes the result, and `prun` runs the launches as a queue. That is the driving pattern the reply describes. The replies say Google grants no private exemptions, and that such traffic is subject to abuse enforcement, rate limiting, or account suspension; the FAQ says it can result in suspension or termination. Google's named alternatives are a Gemini API key or Google Cloud (Vertex AI) authentication for the same `agy` commands.

## Decision (2026-11-29)

No change. `/vet` and `prun` keep dispatching Agy on the consumer sign-in, as they have so far. The maintainer's reasoning: Google's own policy keeps changing, so the setup changes only on explicit notice from Google.

A follow-up the same day asked whether moving agy to the maintainer's second account, a member of the same family group, would reduce the risk to the main Google Account. The evidence does not establish that it would. The family shares one Antigravity quota, and unverified forum reports describe Antigravity suspensions reaching several members of a family group, including a family manager, without establishing what triggered them. In personal posts on 2026-11-29, Google employees described Antigravity Terms enforcement as disabling Antigravity only, not the Google Account; the posts do not amend the terms and do not mention family groups. agy remained on the main account. The evidence and its limits are in [second-account-risk.md](2026-11-29-agy-dispatch-policy/second-account-risk.md).

## Evidence

### E1. What Google says the higher rate covers

`google-antigravity/antigravity-cli` issue #1890 ("agy acp --agent <custom-agent> consumes 4x Gemini quota per token in 1.5.17 vs 1.5.16"), closed as completed. Comment by `yaoshengzhe`, author association COLLABORATOR, 2026-11-27T21:40:52Z, verbatim:

> This is intentional, not a regression. Conversations run by a custom agent (`.agents/agents/*`, plugin agents, and their subagents) are billed as custom-agent requests, which draw quota at a higher rate than the default agent. The default agent and built-in agents are unchanged.
>
> For the standard rate, run without `--agent` and put your instructions in rules (`AGENTS.md`/`GEMINI.md`) or skills.

The comment gives no multiplier; the issue's reporter measured 4.00x for one ACP custom agent. `agy changelog` for 1.5.17 through 1.5.20 mentions no quota multiplier.

`pingdotgg/t3code#44967` first suggested that ACP sessions logging `agentScript=true` without `--agent` might draw the higher rate. A later comment in the same issue (mameikagou, 2026-11-28T15:47:56Z, agy 1.5.18) reports two tests. In the log test, non-empty `mcpServers`, a `systemPrompt.append`, or both set `agentScript=true`. In the quota test, plain, MCP-only, MCP plus append, and a live T3 reproduction each drew 1.000x, while an `agy acp --agent <custom>` positive control drew 4.000x. The issue is closed. `nightly-labs/openbot#18633` (ACP sessions with MCP servers log `agentScript=true`) is open and unmeasured. So `agentScript` marks session-level configuration, not the billing tier.

### E2. How our code starts agy

- `/vet`: `skills/implement-review/scripts/dispatch-gemini.py:1052-1071` builds `agy --input-format stream-json --output-format stream-json --model <m> --effort <e> --mode accept-edits --dangerously-skip-permissions --add-dir <snapshot> --print-timeout <t>s --log-file <state-dir>/agy.log`. Lines `:1072-1075` build one `{"event": "user", "message": {"content": <relay prompt>}}` line, written to stdin at `:1107`.
- `prun`: `skills/prun/scripts/dispatch-task-agy.py:1391-1425` builds the same shape: stream-json in and out, `--model`, `--log-file`, `--effort` for Gemini models, `--mode`, `--print-timeout`, and optionally `--sandbox`, `--dangerously-skip-permissions`, `--add-dir`, `--conversation <id>`. The relay goes in as a user event (`:1426-1428`, written at `:1465`).
- Other callers: `scripts/agent-quota.py:202-215` runs `agy -p "/usage" --output-format json`, a zero-turn quota read, for the status line and the `/vet` usage snapshot. `scripts/agent_models.py:322` runs `agy models`, and `:1394` runs `agy -p <prompt> --log-file <log>` to confirm which model a role actually runs on.
- `grep -nE '"acp"|"agentapi"|systemPrompt|system_prompt|"--agent"'` over both dispatchers returns nothing. The only `--agent` strings under `skills/` and `scripts/` belong to our own `guard.py --agent codex` hook.

### E3. No custom agents or plugin agents are configured

- `.agents/agents/` is absent in agent-config, anywhere-agents, `~`, and every `~/PycharmProjects/*` repository. Every `.agents/` directory found holds only `skills/`.
- `~/.gemini/config/` holds `config.json`, an empty `mcp_config.json`, an empty `plugins/`, and no `agents/`, `agents.json`, or `plugins.json`. `config.json` enables only the built-in `swarm` plugin, which ships no agent definition.
- `agy plugin list` prints `No plugins installed.`; `agy agents` prints nothing; `~/.gemini/antigravity-cli/settings.json` sets no agent. Installed agy: 1.5.20.
- Sign-in: `GEMINI_API_KEY` is unset, no Application Default Credentials variables are set, and `settings.json` holds only `model` and `trustedWorkspaces` (no `modelProvider`). `agy -p "/usage"` reports subscription 5-hour and weekly limits for the Gemini and the Claude-and-GPT model groups, so agy runs on a Google account sign-in, not an API key.

### E4. Session classification in our own logs

`scripts/tally_agentscript.py` in this note's folder (`2026-11-29-agy-dispatch-policy/`) walks `$TMPDIR` and `/private/tmp` for files named `agy.log` modified since 2026-11-20 and reads the `Creating new cascade trajectory (agentScript=...)` and `Language server version:` lines. Output on 2026-11-28, before the round-1 review dispatches added one `/vet` log:

```
agy.log files since 2026-11-20: total=2460 agentScript=true:0 agentScript=false:823 no-line:1637
  150  agy 1.5.16  prun  agentScript=false
   42  agy 1.5.16  vet   agentScript=false
   54  agy 1.5.17  prun  agentScript=false
   23  agy 1.5.17  vet   agentScript=false
  335  agy 1.5.18  prun  agentScript=false
  124  agy 1.5.18  vet   agentScript=false
   36  agy 1.5.19  prun  agentScript=false
   38  agy 1.5.19  vet   agentScript=false
    6  agy 1.5.20  prun  agentScript=false
   15  agy 1.5.20  vet   agentScript=false
```

So 631 classified runs on 1.5.17 or later (431 prun, 200 /vet), all `false`. Of the 1,637 files with no classification line, 1,629 also lack a `Language server version` line: 1,622 are test-suite stubs under 1 KB (1,621 name the placeholder model `unlisted-noise`, one names `gemini-3.8-flash-high`), and 7 are dispatcher stdout captures saved under the name `agy.log`, each starting with `STATE-DIR` and pointing at a state directory whose real log is already counted as `false`. The other 8 are real prun runs that log `Print mode: resuming conversation <id>`; a `--conversation` continuation opens no new trajectory.

### E5. Google's policy on wrapping headless agy

- Antigravity FAQ (`https://antigravity.google/docs/faq`), question "Can I use Antigravity CLI headless mode in third-party coding agents or automate account switching?", verbatim: "Antigravity CLI headless mode (agy -p) is intended for direct scripting and CI workflows. Wrapping agy inside third-party coding agents or applications, or automating account rotation, is not supported under consumer plans."
- Same FAQ, "Why can't I use third-party software (such as Claude Code, OpenClaw, or OpenCode) with my Antigravity login?", verbatim opening: "Using third-party software, tools, or services to access Antigravity is a violation of our Terms of Service and severely degrades the experience for legitimate product users. Such actions can result in suspension or termination of your account."
- `google-antigravity/antigravity-cli#1411`, `manirajc` (COLLABORATOR), 2026-11-06T09:10:46Z. Supported: "Direct scripting and CI workflows using agy -p on a single personal account". Not supported: "Extracting or proxying OAuth tokens into non-ACP third-party agents (such as Claude Code, OpenClaw, or OpenCode), wrapping agy -p inside third-party autonomous agents/queues, or using multi-account rotation/pooling hubs (such as CLIProxyAPI) violates the Terms of Service. For third-party agents or unattended automation, use a Google AI Studio API key (GEMINI_API_KEY) or Vertex AI." It opens that policy part with "Google does not grant private exemptions from the Terms of Service or FAQ; the same rules apply to all users". The same reply says `agy -p`, `agy acp`, and interactive agy share the same 5-hour and weekly quota buckets at the same per-token weights.
- `google-antigravity/antigravity-cli#1493` ("Is using `agy acp` from a non-editor ACP client permitted under the Additional Terms?"), `manirajc` (COLLABORATOR), 2026-11-12T04:50:43Z, on consumer plans (oauth-personal, Free through Ultra). Supported: "Running agy -p directly from your own deterministic scripts, Git hooks, or CI workflows on a single account". Not permitted: "Having another agent, autonomous loop, or background task queue generate prompts and drive agy acp or agy -p programmatically is not permitted on consumer OAuth". Section 6 of the Additional Terms "applies to using the Service in connection with third-party tools or harnesses regardless of whether the wrapper extracts the raw OAuth token or spawns agy acp / agy -p as a subprocess, and there is no carve-out for single-account or personal use." Such traffic "is subject to automated abuse enforcement, rate limiting, or account suspension under Section 6." The permitted route for a personal harness is a Gemini API key (for `agy -p`, `"modelProvider": "gemini"` in `~/.gemini/antigravity-cli/settings.json`) or Google Cloud Application Default Credentials.
- `google-antigravity/antigravity-cli#1597` ("Using Antigravity custom agent lead to an account ban"), `manirajc`, 2026-11-17T05:00:11Z: "accessing Antigravity with third-party software, wrappers, or proxies (such as Claude Code, OpenCode, or OpenClaw) is not permitted", with an appeal form and a one-appeal limit for suspended accounts.

## Paths to the higher rate

Under E1, a conversation draws the higher rate when a custom agent runs it. Agy discovers custom agents in a workspace's `.agents/agents/`, `.agents/agents.json`, `.agents/plugins/`, and `.agents/plugins.json` (or the legacy `.agent/`, `_agents/`, `_agent/` folders, up to the repository root), in the user-level `~/.gemini/config/agents/`, `agents.json`, `plugins/`, and `plugins.json`, and in installed plugins; the default agent can also create one during a session with its `define_subagent` tool. No custom agent is configured here (E3). `scripts/subagents.py` in this note's folder reads the stream logs (`tail`) of retained real Agy runs since 2026-11-20, those whose `agy.log` has a language-server line (test stubs and Codex or Grok prun units are skipped). It ran later on 2026-11-28, after the first three review rounds had added three `/vet` runs to the E4 table, and counted 834 runs, 641 of them on 1.5.17 or later. No run called `define_subagent`. One prun run, on 1.5.16, made four `invoke_subagent` calls, all with the built-in `research` type, which E1 leaves at the standard rate. A future workspace or user configuration could supply a custom agent, or the default agent could define and invoke one during a session.

## Limits

- No controlled quota measurement was made on this account. The billing conclusion rests on Google's stated rule (E1) and on what our launches select (E2, E3); the logs (E4) are consistent with it, and the t3code measurement shows that `agentScript` is not the billing tier.
- The logs cover this machine since 2026-11-20 and only state directories that still exist.
- How Google detects or enforces the policy in E5 is not public. Nothing here shows whether our runs have been flagged.
