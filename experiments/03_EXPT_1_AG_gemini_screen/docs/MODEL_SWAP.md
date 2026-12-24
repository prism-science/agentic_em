# MODEL_SWAP.md — Antigravity CLI (`agy`) + Gemini 4 Neon (High) port

`EXPT_1_AG` runs **Antigravity CLI (`agy` `1.5.25`)** pinned to **`gemini-4-neon-high`**
(**Gemini 4 Neon (High)**), replacing Claude Code (`2.1.316`) + `claude-opus-5-5`.

This document specifies how each load-bearing harness requirement maps from Claude Code
to `agy` `1.5.25` while holding the science task, guidance library (`sha 1fc44f5cdc30`),
prompt text, CryoSPARC broker, and arm structures fixed.

---

## Pinned CLI and model references

All four places must agree on `gemini-4-neon-high`:

| file | field | purpose |
|---|---|---|
| `harness/local/sandbox-run` | `MODEL=gemini-4-neon-high` | authoritative `--model` flag passed to `agy` |
| `harness/audit.py` | `PINNED = "gemini-4-neon-high"` | post-run model-consistency check |
| `harness/gateway/emgw/launcher.py` | `"pinned_model": "gemini-4-neon-high"` | recorded into `run_meta.json` |
| `harness/config/site.yaml` | `agent_cli.model: gemini-4-neon-high` | site documentation |

CLI binary: `<HOME>/.gemini/bin/agy` (`1.5.25`; SHA-256 recorded in
`DEVIATIONS.md`).

---

## Load-bearing harness mapping (`agy` `1.5.25`)

| requirement | `EXPT_1` (Claude Code) | `EXPT_1_AG` (Antigravity CLI `agy`) |
|---|---|---|
| **Headless execution & session resume** | `claude-hold` + `claude -p --resume <sid> --input-format stream-json --output-format stream-json --dangerously-skip-permissions` | `agy -p <prompt> [--resume <conv_id>] --model gemini-4-neon-high --output-format stream-json --dangerously-skip-permissions --print-timeout 0` (`agy -p` natively waits for background `run_command` tasks and subagents until all finish when `--print-timeout 0`) |
| **Shared context (inherited by all agents)** | `CLAUDE.md` (brief + TOOLS, 21.9 KB) | `GEMINI.md` (byte-identical brief + TOOLS, 21.9 KB — fits cleanly under Antigravity's 24,000-byte per-file rule cap without truncation) |
| **Top-level-only context** | `LIBRARY.md` via `--append-system-prompt-file` (39–44 KB: org note, roster, index, walkthrough) | `LIBRARY.md` (byte-identical 39–44 KB) injected into the top-level lead **only** (`conversationId == rootConversationId`) by `.agents/hooks.json` `SessionStart` -> `injectSteps[0].systemMessage` (verified zero truncation at 45 KB; subagents receive `{}`) |
| **Custom subagents (arm2 / arm3)** | `.claude/agents/<name>.md` | `.agents/agents/<name>.md` (byte-identical prompt body, YAML frontmatter with `subagent: true`, `mainAgent: false`, `model: inherit`, and `tools: [read_file, write_file, edit_file, run_command, manage_task, send_message]`) |
| **Tool deny-list & isolation** | `--settings /etc/agentic-em/settings.json` (`permissions.deny`) | `.agents/hooks.json` `PreToolUse` (`matcher: "*"`, bound read-only inside `bwrap`) hard-denies web/browser/marketplace/workflow/swarm/schedule/`define_subagent` tools in all arms, denies `invoke_subagent` in `arm1`, restricts `invoke_subagent` in `arm2`/`arm3` to the arm's rendered specialist roster (blocking `self`, `research`, `browser`, `image-generator`), and prevents subagents from spawning nested subagents |
| **Subagent attribution & arm3 scope** | `PreToolUse` on `Bash` reading `agent_type` / `agent_id`, prepending `export EMGW_AGENT=...` | `PreToolUse` on `run_command` rewriting `CommandLine` via `overwrite`: lead (`conversationId == rootConversationId`) tags `EMGW_AGENT=lead`; subagent (`conversationId != rootConversationId`) resolves `TypeName` deterministically from `brain/<rootConversationId>/.system_generated/logs/transcript_full.jsonl` (`step_index` 1-to-1 positional match of `invoke_subagent` call to child `conversationId`) |
| **Sandbox authentication** | `CLAUDE_CODE_OAUTH_TOKEN` env var | Host `agy` OAuth credentials accessed inside `bwrap --unshare-all` via per-run filtered `xdg-dbus-proxy --filter --talk=org.freedesktop.secrets` socket + read-only `~/.config/antigravity` bind mount; private `/home/agent` hides all host files and other conversations |
| **Egress allow-list** | `egress.py` allows `api.anthropic.com:443` only | `egress.py` allows only `daily-cloudcode-pa.googleapis.com:443`, `aicode.googleapis.com:443`, `www.googleapis.com:443`, and `oauth2.googleapis.com:443` (blocks auto-updater, telemetry, and all public web access — scientific-integrity guard against looking up EMPIAR-10853) |
| **Token & model accounting** | `stream.jsonl` `assistant` + `result` events | Lead `stream.jsonl` (`init`, `step_update`, `result`) **plus** all sandbox `brain/*/.system_generated/logs/transcript_full.jsonl` files (copied to `results/<run>/brain_transcripts/` on collection) for exact per-agent, per-call `input_tokens`, `output_tokens`, `thinking_tokens`, `cache_read_tokens`, and `model` |
| **Quota / rate-limit pausing** | `rate_limit_event` in `stream.jsonl` | `launcher.py` polls `agy usage` (`Gemini Models` 5-hour and weekly windows) and watches `stream.jsonl`/transcripts for HTTP 429 / quota-exhausted errors, freezing all running units until reset + 60 s and recording pauses in `state.json` |

---

## Verification commands

After any gateway change, restart the gateway first:

```bash
systemctl --user restart agentic-em-ag-gateway
```

Then verify:

1. **Sandbox isolation & egress allow-list:**
   ```bash
   harness/local/sandbox-run setup_test arm3 selftest
   ```
2. **Model smoke test (must report `gemini-4-neon-high` / Gemini 4 Neon (High)):**
   ```bash
   harness/local/sandbox-run setup_test arm1 smoke
   ```
3. **Context, subagent attribution, tool denial, and arm3 scope:**
   Run `harness/setup_tests/ctx_tests.sh`.

---

## Cost accounting note

Unlike Claude Code's `result.total_cost_usd`, `agy` reports exact token counts
(`input_tokens`, `output_tokens`, `thinking_tokens`, `cache_read_tokens`) per model call
and per agent, without an inline USD field. When computing API-equivalent USD in
`analyze_runs.py` and `eval/scripts/s9_cost_timeline.py`, record the exact per-token
Gemini 4 Neon pricing rates and the date taken in `DEVIATIONS.md` and `COMPARISON.md`.
