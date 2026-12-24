# Running it

## The launch command

From inside the run directory:

```bash
export CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0     # see below — do not omit
export CLAUDE_CODE_AUTO_COMPACT_WINDOW=200k

claude -p "$(cat KICKOFF.txt)" \
  --model claude-opus-5-5 \
  --output-format stream-json --verbose \
  --append-system-prompt "$(cat ORG.md)" \
  --settings .claude/settings.json \
  --dangerously-skip-permissions \
  --tools Bash,Edit,Read,Write,NotebookEdit,Agent \
  > stream.jsonl 2> stderr.log
```

Flag by flag, because each of these was paid for:

| Flag / variable | Why |
|---|---|
| `--append-system-prompt "$(cat ORG.md)"` | `ORG.md` must reach **only the lead**. Putting it in `CLAUDE.md` would hand every specialist the roster and the delegation instructions, and they would start delegating to each other. (If your Claude Code has `--append-system-prompt-file`, use that instead.) |
| `--output-format stream-json --verbose` | the full event stream, to a file. It is how you see what happened, recover the session id, and count delegations afterwards. Without it you get the final message and nothing else. |
| `--tools …` | names the exact tool set. Note `Agent` is present for the lead and would be absent for a single-agent run. Removing a tool here removes it from the model's tool set; `settings.json` denials are a second layer, not a substitute. |
| `--settings .claude/settings.json` | permission denials (generic subagents, and whatever else you decided). |
| `--dangerously-skip-permissions` | unattended. Understand what you are allowing before you type it; see `03_ENVIRONMENT.md` §3. |
| `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` | **the one that bit us.** In `-p` mode Claude Code kills background subagents and shells ~10 minutes after the lead's last turn, and exits. With hours-long `wait` commands running in background that destroys the run. `0` = wait indefinitely; the lead is re-prompted as each finishes. |
| `CLAUDE_CODE_AUTO_COMPACT_WINDOW=200k` | compact the lead's conversation at a known point rather than wherever the default falls. Pick a value and keep it fixed across runs you want to compare. |

## The supervisor loop

The session will end before the work does — idle, crash, usage limit, or
because it is actually finished. The supervisor restarts it with `CONTINUE.txt`
against the same session id until the hand-in is complete.

`scripts/run_lead.sh` is a ~60-line version of this. Its logic:

```
start session, capture session_id from the first stream-json event
loop:
    session exits
    if DONE exists and hand-in check passes      -> stop, success
    if continuations >= MAX                      -> stop, give up
    if session ended on a usage limit            -> wait, then resume (not counted)
    if session crashed mid-turn (no result event) -> resume (counted separately)
    otherwise                                     -> resume with CONTINUE.txt
    claude -p --resume $session_id "$(cat CONTINUE.txt)" <same flags>
```

Recover the session id from the first line of `stream.jsonl`:

```bash
session_id=$(head -1 stream.jsonl | python3 -c 'import json,sys; print(json.load(sys.stdin)["session_id"])')
```

Distinguishing the exit causes matters: a usage-limit stop is not the agent's
fault and should not consume a continuation, while "ended cleanly without
`DONE`" usually means the lead thought it was finished and was wrong — which is
exactly when you want to append a line to `CONTINUE.txt` naming what is
missing.

## The hand-in check

Do not accept `DONE` on trust. Ours required, for at least one final map:
the unsharpened map, both half maps, the refinement and FSC masks, the FSC
curve and reported resolution, the sharpening applied, `deliverables/README.md`
describing each file, and `deliverables/route.md`. The brief says this and the
kickoff repeats it; the checker verifies it.

It also rejects clean-up and classification outputs standing alone — the brief
spells that out, because an agent will otherwise hand in a heterogeneous
refinement and call it a map:

> Results from clean-up or classification steps alone (for example
> heterogeneous refinement or 2D/3D classification) are intermediate, not a
> final answer.

## What to watch while it runs

- **`stream.jsonl`** — grep for `tool_use` with name `Agent` to see delegation
  as it happens, and for `is_error` to see what is failing.
- **The agent's notebook** (`notebook.md`). This is the best single view of
  what it thinks it is doing, and it is written for a human.
- **CryoSPARC's own job list** for its workspace. Jobs failing in a loop are
  the common failure and are obvious here long before they are obvious in the
  log.
- **GPU utilisation.** A lead that has stopped delegating and started polling
  shows up as idle GPUs and a growing token count.

## What to expect

From motion-corrected micrographs on a 12,299-movie GPCR–G-protein dataset,
with two H200s and 24 cores to itself:

| | |
|---|---|
| wall clock | ~42 h, start to hand-in |
| continuations | 0 — one session start to finish; other runs on the same data needed 2–3 |
| `Agent` delegations | 6 across 4 specialists with a blank roster; 18 across 13 with a named one |

Comparable runs have taken 32 h to 54 h. Budget days, not hours, and a
supervisor process that survives your laptop closing — running it under
`systemd --user` with lingering enabled, or in `tmux`, means it comes back
after a reboot and picks up from the session id.

Cost scales with how much the lead waits and how much it delegates, not with
dataset size directly; the single biggest saving is the "don't poll" wording
in TOOLS (`03_ENVIRONMENT.md` §5).
