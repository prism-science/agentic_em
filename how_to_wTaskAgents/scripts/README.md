# scripts/

| file | status | what it is |
|---|---|---|
| `render.py` | works; tested on `project.example.json` | fills `../templates/*` from a JSON config into a run directory. Refuses to write a file with an unfilled `{PLACEHOLDER}`, strips the guidance comments, and picks one `ORG.md` variant. |
| `project.example.json` | example | every slot, filled with real values from a completed GPCR run so you can see the register each one wants. None of it is right for your project. |
| `run_lead.sh` | works; syntax-checked, not run end to end | kickoff + continue loop, with the environment variables that matter. ~60 lines. The hand-in check is a stub — replace it. |
| `cs_reference.py` | **sketch, not tested** | a scoped CryoSPARC client, so the agent's access limits are enforced rather than requested. Reproduced from a larger service; read it, test every verb on a scratch project, and do not point it at a shared instance on trust. |

Quick start:

```bash
cp project.example.json myproject.json      # then replace every value
python3 render.py myproject.json ~/runs/my_run
# read every file in ~/runs/my_run, especially CLAUDE.md
./run_lead.sh ~/runs/my_run
```
