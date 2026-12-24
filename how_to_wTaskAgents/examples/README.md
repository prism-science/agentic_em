# A complete run, as actually launched

These are the real files from a finished run on a GPCR–G-protein complex with
a 14-residue peptide agonist (MRGPRX2 / cortistatin-14, 12,299 movies, ~42 h,
two H200s), copied unchanged. Read them next to `../templates/` to see what a
filled-in slot looks like in practice.

| file | notes |
|---|---|
| `example_CLAUDE.md` | brief (lines 1–72) + TOOLS (lines 74–322). Everyone sees this. The TOOLS half is the part to study — it is what made the agent competent on a machine it had never seen. |
| `example_ORG.md` | lead only. This is the **blank-roster** variant; read `../05_GETTING_GOOD_RESULTS.md` §1 before copying it, and prefer the named roster. |
| `example_KICKOFF.txt` | the opening prompt. Note the register — it is a colleague's handover note, not a spec, and it repeats the goal and the hand-in on purpose. |
| `example_CONTINUE.txt` | one sentence. It works only because the brief forced a notebook. |
| `example_settings.json` | the denials as run, including web denials you probably want to drop. |
| `example_task-specialist-unassigned.md` | a specialist with no assigned area, 179 words. All fifteen were identical but for the name. |
| `example_task-specialist-with-guidance.md` | a **named** specialist with its section of the lab's written guidance inlined — the shape to copy once you have written yours (`../05_GETTING_GOOD_RESULTS.md` §2). The guidance body itself is elided; see the note inside. |

## Site-specific things in these files, so you know what to replace

- Every path under `/mnt/diffuse-shared/.../runs/arm2_rep1` is that run's own
  work directory. Yours will be somewhere else, and the path appears a dozen times.
- `pod` and `cs` are scoped wrapper commands, not standard tools. See
  `../03_ENVIRONMENT.md` for what they did and the simpler options.
- `/project/` is the CryoSPARC project directory as the server sees it;
  `$IMPORT_DIR` is a per-run staging directory inside it.
- The installed-software table is one particular image, verified at setup.
  Yours will differ — and listing software you have not verified is worse than
  listing none.
- "No web access. Software can't be installed during the run." was a
  deliberate restriction in this run. You probably do not want it.
