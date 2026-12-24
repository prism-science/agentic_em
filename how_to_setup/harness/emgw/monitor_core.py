"""External supervisory monitor engine for EXPT_HET1 (pure LLM, read-only, zero job execution).

Sits outside the processing project and steers the Arm2 orchestrator to prevent context drift
(especially after compaction) and ensure effective use of resources toward the immutable goal.

Key properties:
  - Pure Antigravity CLI (`agy` 1.5.25) + `gemini-4-neon-xhigh` running in its own read-only bwrap
    sandbox with ONLY `read_file` permitted on staged per-checkpoint snapshots.
  - Reads BOTH the orchestrator's AND every subagent's full chain-of-thought (`thinking` blocks
    from `transcript_full.jsonl`), compaction `CHECKPOINT` records, local & PRISM log books /
    deliverables, CryoSPARC job graph, and gateway logs.
  - Triggers:
      1. `compaction`          — immediate synchronous check on lead context compaction
      2. `subagent_compaction` — async check when any task specialist compacts
      3. `scheduled`           — async check every `interval_min` (default 30) ACTIVE minutes
                                 (account quota freezes & kube token lapses excluded)
      4. `final`               — synchronous audit at lead Stop (`NO_TOOL_CALL`, `fullyIdle`)
  - Enforces PathGuard (blocks eval/reference/other experiments/secrets, plus full_context/* & PDFs
    for no_context runs) and no_context de-identification on snapshots and outgoing steering notes.
  - Never stalls a run indefinitely: fails open on error/timeout and bounds Stop refusals.
"""
from __future__ import annotations

import dataclasses as dc
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable

import yaml

from . import accounting, deident
from . import registry as R


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def iso_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


# ── config ───────────────────────────────────────────────────────────────────
@dc.dataclass
class MonitorConfig:
    enabled: bool = True
    model: str = R.MONITOR_MODEL
    cli_version: str = R.AGY_VERSION
    interval_min: float = 30.0
    trigger_on_lead_compaction: bool = True
    trigger_on_subagent_compaction: bool = True
    min_gap_s: float = 120.0
    trigger_on_final: bool = True
    ack_grace_invocations: int = 5
    max_redeliveries: int = 3
    max_checkpoints: int = 320
    max_final_checkpoints: int = 2
    timeout_s: float = 300.0
    max_session_checkpoints: int = 20
    inline_digest_max_chars: int = 70000
    lead_cot_max_chars: int = 180000
    subagent_cot_max_chars: int = 120000
    max_subagent_files: int = 30
    max_logbook_file_chars: int = 40000
    max_logbook_total_chars: int = 220000
    tick_s: float = 60.0
    deny_globs: list[str] = dc.field(default_factory=lambda: [
        "*/eval_rep*", "*/eval_rep*/*", "*/eval/*", "*/results/analysis*",
        "*/reference*", "*/ref_maps/*", "*EMD-*", "*76336*", "*76337*", "*12DM*", "*12dm*",
        "*72030*", "*9PYC*", "*/evaluator*", "*/.agentic_em_private*",
        "*/EXPT_1/*", "*/EXPT_2/*", "*/EXPT_1_AG/*", "*/EXPT_1_AG_MODELCMP/*",
        "*/EXPT_MON/*", "*/EXPT_MON_wExplicitAdds/*", "*/EXPT_MON_VAL/*", "*/oversight/*",
    ])
    extra_deny_globs_for_no_context: list[str] = dc.field(default_factory=lambda: [
        "*/EXPT_HET1/full_context/*", "*/EXPT_HET1/*.pdf", "*Souza*", "*cryoPRISM*",
    ])

    @classmethod
    def load(cls, path: Path | None = None) -> "MonitorConfig":
        p = path or (R.HARNESS / "config" / "monitor.yaml")
        if not p.is_file():
            return cls()
        raw = yaml.safe_load(p.read_text()) or {}
        m = raw.get("monitor") or {}
        g = raw.get("guard") or {}
        fields = {f.name for f in dc.fields(cls)}
        kw = {k: v for k, v in m.items() if k in fields}
        if "deny_globs" in g:
            kw["deny_globs"] = list(g["deny_globs"])
        if "extra_deny_globs_for_no_context" in g:
            kw["extra_deny_globs_for_no_context"] = list(g["extra_deny_globs_for_no_context"])
        return cls(**kw)

    def to_dict(self) -> dict:
        return dc.asdict(self)

    def config_hash(self) -> str:
        return sha(json.dumps(self.to_dict(), sort_keys=True))[:16]


# ── path guard ───────────────────────────────────────────────────────────────
class GuardError(PermissionError):
    pass


class PathGuard:
    """Restricts every host file read by the monitor to explicit allowed roots and blocks sensitive globs."""

    def __init__(self, allowed_roots: list[Path | str], deny_globs: list[str]):
        self.roots = [Path(r).resolve() for r in allowed_roots]
        self.deny = list(deny_globs)

    def check(self, p: Path | str) -> Path:
        rp = Path(p).resolve()
        s = str(rp)
        for g in self.deny:
            if fnmatch.fnmatch(s, g) or fnmatch.fnmatch(s.lower(), g.lower()):
                raise GuardError(f"monitor PathGuard denied {s} (matches {g})")
        if not any(rp == r or r in rp.parents for r in self.roots):
            raise GuardError(f"monitor PathGuard denied {s} (outside allowed roots)")
        return rp

    def read_text(self, p: Path | str, limit: int | None = None) -> str:
        rp = self.check(p)
        t = rp.read_text(errors="replace")
        return t if limit is None else t[:limit]


# ── structured JSONL log & persistent state ──────────────────────────────────
class MonitorLog:
    def __init__(self, log_dir: Path, run_name: str, arm: str, cfg_hash: str):
        self.dir = Path(log_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "monitor.jsonl"
        self.run_name, self.arm, self.cfg_hash = run_name, arm, cfg_hash
        self._lock = threading.Lock()

    def emit(self, event: str, **fields: Any) -> dict:
        rec = {
            "ts": iso_now(),
            "run": self.run_name,
            "arm": self.arm,
            "config_hash": self.cfg_hash,
            "event": event,
            **fields,
        }
        line = json.dumps(rec, default=str) + "\n"
        with self._lock:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line)
        return rec


class MonitorState:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.data = self._load()

    def _default(self) -> dict:
        return {
            "active_s": 0.0,
            "frozen_s": 0.0,
            "last_t": None,
            "frozen": False,
            "freeze_reason": None,
            "last_cp_active_s": 0.0,
            "checkpoints": 0,
            "final_checkpoints": 0,
            "lead_invocations": 0,
            "root_conv_id": None,
            "reference": None,
            "seen_compactions": {},         # conv_id -> last_seen CHECKPOINT step_index (or drop step_index)
            "compaction_events": [],        # chronological log of detected compactions
            "last_lead_step_seen": -1,
            "mon_session_id": None,
            "mon_session_checkpoints": 0,
            "interventions": [],
            "history": [],
        }

    def _load(self) -> dict:
        base = self._default()
        if self.path.is_file():
            try:
                loaded = json.loads(self.path.read_text())
                if isinstance(loaded, dict):
                    base.update(loaded)
            except Exception:
                pass
        return base

    def save(self) -> None:
        with self.lock:
            tmp = self.path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(self.data, indent=1, default=str))
            tmp.replace(self.path)


# ── active-time clock (excludes account freezes & kube token lapses) ─────────
class ActiveClock:
    def __init__(self, cfg: MonitorConfig, state: MonitorState, clock: Callable[[], float] = time.time):
        self.cfg, self.state, self.clock = cfg, state, clock

    def advance(self, now: float | None = None) -> float:
        t = self.clock() if now is None else now
        with self.state.lock:
            d = self.state.data
            if d["last_t"] is not None and t > d["last_t"]:
                dt_s = t - d["last_t"]
                if d["frozen"]:
                    d["frozen_s"] += dt_s
                else:
                    d["active_s"] += dt_s
            d["last_t"] = t
            return float(d["active_s"])

    def start(self, now: float | None = None) -> None:
        with self.state.lock:
            if self.state.data["last_t"] is None:
                self.state.data["last_t"] = self.clock() if now is None else now
                self.state.save()

    def freeze(self, reason: str = "paused", now: float | None = None) -> None:
        with self.state.lock:
            self.advance(now)
            self.state.data["frozen"] = True
            self.state.data["freeze_reason"] = reason
            self.state.save()

    def unfreeze(self, now: float | None = None) -> None:
        with self.state.lock:
            self.advance(now)
            self.state.data["frozen"] = False
            self.state.data["freeze_reason"] = None
            self.state.save()

    def is_frozen(self) -> bool:
        with self.state.lock:
            return bool(self.state.data["frozen"])

    def scheduled_due(self, now: float | None = None) -> bool:
        with self.state.lock:
            a = self.advance(now)
            d = self.state.data
            if d["frozen"] or d["checkpoints"] >= self.cfg.max_checkpoints:
                return False
            return (a - d["last_cp_active_s"]) >= self.cfg.interval_min * 60.0

    def gap_ok(self, now: float | None = None) -> bool:
        with self.state.lock:
            a = self.advance(now)
            d = self.state.data
            return (a - d["last_cp_active_s"]) >= self.cfg.min_gap_s


# ── transcript & CoT parser ──────────────────────────────────────────────────
def _read_jsonl(path: Path) -> list[dict]:
    out = []
    if not path.is_file():
        return out
    with path.open(errors="replace") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    return out


def detect_compactions_in_steps(steps: list[dict], last_seen_step: int) -> list[dict]:
    """Find new context compaction events in an `agy` transcript after `last_seen_step`.

    Detects BOTH:
      1. Explicit `type == "CHECKPOINT"` steps (agy 1.5.25 native compaction marker,
         content starting with "# Resuming from a compaction").
      2. Heuristic fallback: sudden >35% drop in total context (`input_tokens + cache_read_tokens`)
         after reaching >= 50,000 tokens without an intervening CHECKPOINT step.
    """
    events = []
    prev_tot = 0
    saw_checkpoint_recently = False
    for d in steps:
        si = int(d.get("step_index") if d.get("step_index") is not None else -1)
        dtype = d.get("type")
        if dtype == "CHECKPOINT":
            saw_checkpoint_recently = True
            if si > last_seen_step:
                events.append({
                    "kind": "checkpoint",
                    "step_index": si,
                    "ts": d.get("created_at"),
                    "summary_excerpt": str(d.get("content") or "")[:3000],
                    "prev_tokens": prev_tot,
                })
        elif dtype == "PLANNER_RESPONSE":
            tot = int(d.get("input_tokens") or 0) + int(d.get("cache_read_tokens") or 0)
            if prev_tot >= 50000 and tot > 0 and tot < prev_tot * 0.65 and not saw_checkpoint_recently:
                if si > last_seen_step:
                    events.append({
                        "kind": "token_drop",
                        "step_index": si,
                        "ts": d.get("created_at"),
                        "prev_tokens": prev_tot,
                        "new_tokens": tot,
                        "summary_excerpt": "",
                    })
            if tot > 0:
                prev_tot = tot
            saw_checkpoint_recently = False
    return events


def format_transcript_markdown(who: str, cid: str, steps: list[dict], *,
                               max_chars: int, highlight_after_step: int = -1,
                               brief: str = "") -> str:
    """Render an agent's transcript (including thinking/CoT, tool calls, outputs, compactions) to readable Markdown."""
    header = [f"# Agent Transcript: `{who}` (`{cid}`)", f"Total recorded steps: {len(steps)}"]
    if brief:
        header.append(f"\n## Original Brief\n{brief[:4000]}\n")

    entries: list[str] = []
    for d in steps:
        si = int(d.get("step_index") if d.get("step_index") is not None else -1)
        dtype = d.get("type")
        ts = d.get("created_at") or ""
        marker = " [NEW]" if (highlight_after_step >= 0 and si > highlight_after_step) else ""

        if dtype == "CHECKPOINT":
            entries.append(
                f"## Step {si} — CONTEXT COMPACTION CHECKPOINT ({ts}){marker}\n"
                f"{str(d.get('content') or '')[:8000]}\n"
            )
        elif dtype == "PLANNER_RESPONSE":
            it = int(d.get("input_tokens") or 0)
            ct = int(d.get("cache_read_tokens") or 0)
            ot = int(d.get("output_tokens") or 0)
            parts = [f"### Step {si} — Model Turn ({ts}, ctx={it + ct:,} tok, out={ot:,}){marker}"]
            thinking = str(d.get("thinking") or "").strip()
            if thinking:
                parts.append(f"**Chain of Thought (`thinking`):**\n{thinking[:3500]}")
            content = str(d.get("content") or "").strip()
            if content:
                parts.append(f"**Assistant Message:**\n{content[:3000]}")
            tcs = d.get("tool_calls") or []
            if tcs:
                tc_lines = []
                for tc in tcs:
                    name = tc.get("name")
                    args = tc.get("args") or {}
                    if name == "invoke_subagent":
                        tc_lines.append(
                            f"- `invoke_subagent` -> **{args.get('TypeName')}** (role: {args.get('Role')}): "
                            f"{str(args.get('Prompt', ''))[:1200]}"
                        )
                    elif name == "run_command":
                        tc_lines.append(f"- `run_command`: `{str(args.get('CommandLine', ''))[:500]}`")
                    else:
                        tc_lines.append(f"- `{name}`: {json.dumps(args, default=str)[:400]}")
                parts.append("**Tool Calls:**\n" + "\n".join(tc_lines))
            entries.append("\n".join(parts) + "\n")
        elif dtype == "GENERIC":
            txt = str(d.get("content") or "").strip()
            if txt and "A pre-tool hook changed the arguments" in txt:
                txt = txt.split("\n\n", 1)[-1]
            if txt:
                snippet = txt if len(txt) <= 1000 else (txt[:500] + "\n...[truncated]...\n" + txt[-400:])
                entries.append(f"#### Step {si} — Tool Output ({ts}){marker}\n```\n{snippet}\n```\n")
        elif dtype == "SYSTEM_MESSAGE":
            txt = str(d.get("content") or "").strip()
            if "# Reference library: index" in txt or "# Roster: task specialists" in txt:
                entries.append(f"#### Step {si} — System Injection (LIBRARY/ORG omitted; see immutable reference){marker}\n")
            elif txt:
                entries.append(f"#### Step {si} — System Message ({ts}){marker}\n{txt[:1500]}\n")
        elif dtype == "ERROR_MESSAGE":
            err = str(d.get("error") or d.get("content") or "").strip()
            entries.append(f"#### Step {si} — ERROR ({ts}){marker}\n{err[:1000]}\n")

    head_str = "\n".join(header) + "\n\n---\n\n"
    # Keep the most recent entries within max_chars budget, always preserving CHECKPOINT entries.
    budget = max(4000, max_chars - len(head_str))
    selected: list[str] = []
    used = 0
    for e in reversed(entries):
        if used + len(e) <= budget or ("CONTEXT COMPACTION CHECKPOINT" in e and used < budget * 1.15):
            selected.append(e)
            used += len(e)
        else:
            break
    selected.reverse()
    omitted = len(entries) - len(selected)
    notice = f"*(Omitted {omitted} earliest steps to fit budget; showing latest {len(selected)} steps.)*\n\n" if omitted > 0 else ""
    return head_str + notice + "\n".join(selected)


def extract_subagent_briefs(root_steps: list[dict]) -> dict[str, dict]:
    """Map child conversation_id -> {type_name, role, prompt, step_index} from root transcript."""
    steps_by_idx = {d.get("step_index"): d for d in root_steps if d.get("step_index") is not None}
    out: dict[str, dict] = {}
    for idx, d in steps_by_idx.items():
        if d.get("type") == "PLANNER_RESPONSE" and d.get("tool_calls"):
            for j, tc in enumerate(d["tool_calls"]):
                if tc.get("name") == "invoke_subagent":
                    args = tc.get("args") or {}
                    res = steps_by_idx.get(idx + 1 + j, {})
                    content = str(res.get("content", ""))
                    if '"conversationId"' in content:
                        pos = content.find('"conversationId"')
                        for tok in content[pos:pos + 140].split('"'):
                            if len(tok) == 36 and tok.count("-") == 4:
                                out[tok] = {
                                    "type_name": str(args.get("TypeName") or "subagent"),
                                    "role": str(args.get("Role") or ""),
                                    "prompt": str(args.get("Prompt") or ""),
                                    "step_index": idx,
                                }
                                break
    return out


# ── monitor JSON parsing ─────────────────────────────────────────────────────
def parse_json_obj(text: str) -> dict:
    """Extract the last/best top-level JSON object from the monitor's response."""
    m = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text or "", re.S)
    cands = list(reversed(m))
    s = text or ""
    start = s.find("{")
    raw_cands = []
    while start != -1:
        depth, instr, esc, end = 0, False, False, None
        for i in range(start, len(s)):
            ch = s[i]
            if instr:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    instr = False
                continue
            if ch == '"':
                instr = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if end is None:
            break
        raw_cands.append(s[start:end])
        start = s.find("{", end)
    cands.extend(reversed(raw_cands))
    for c in cands:
        try:
            d = json.loads(c)
            if isinstance(d, dict) and "verdict" in d:
                return d
        except ValueError:
            continue
    for c in cands:
        try:
            d = json.loads(c)
            if isinstance(d, dict):
                return d
        except ValueError:
            continue
    raise ValueError("no JSON object found in monitor reply")


# ── monitor prompts ──────────────────────────────────────────────────────────
MONITOR_GEMINI_MD = """# External Supervisory Monitor — Read-Only Role

You are an **independent, read-only external Monitor** supervising an autonomous cryo-EM processing run
(an orchestrator + task-specialist team). You sit completely outside the project:
- You **cannot** execute CryoSPARC jobs, run shell commands, edit files, or talk directly to specialists.
- You **can** inspect read-only snapshots under `/home/monitor/run/snapshots/` using read-only file tools (`view_file`, `list_dir`, `grep_search`), including:
  - `00_IMMUTABLE_REFERENCE/` — the original immutable charter, organization note, and kickoff instructions.
  - `01_DIGEST.md` — active time, compaction alerts, CryoSPARC job graph & GPU-hours, gateway summary, deliverables checklist, per-task validator outcomes/escalations (Section `4b`), and prior monitor history.
  - `02_LEAD_COT.md` — the orchestrator's chain of thought (`thinking`), messages, tool calls, and compaction summaries.
  - `03_SUBAGENTS_COT/` — each task specialist's brief, chain of thought (`thinking`), tool outputs, and final reports.
  - `04_LOGBOOKS_AND_OUTPUTS/` — local notes, PRISM `$WORK_DIR` file tree, `notebook.md`, `deliverables/`, FSC tables, and job records.

## Your Objective
Steer the **orchestrator** (and only the orchestrator) when needed so that:
1. **Goal, Heterogeneity Depth, & Thorough Map Polishing (Anti-Satisficing):** Work stays tightly aligned with the immutable original goal of exhaustively uncovering, separating, and independently refining the distinct macromolecular populations and conformational/compositional states in this clarified whole-cell lysate. Ensure the team does NOT converge prematurely or sacrifice map quality (upstream particle recovery, box size, directional isotropy `cFAR`/`SCF`/`3DFSC`, optics/CTF refinement, RBMC/Bayesian polishing, or focused local refinement) just to move faster — **there is no wall-clock penalty for thorough polishing**, and **nominal FSC alone must never dictate keep/drop decisions** over real-space density continuity, low noise, isotropy, and map-to-model fit.
2. **High-Resolution-Only Atomic Modeling & Unbiased De Novo Identification:** Verify that for every **genuinely high-resolution refined state** (~3.5–4.0 Å or better), the team performs unbiased de novo tracing & sequence identification against the offline whole-organism `sequences/` files (e.g., **ModelAngelo** + **HMMER**/**BLASTP**) to identify resolved complexes and any unassigned bound factors, builds/refines atomic models with **Phenix** (`phenix.real_space_refine`, `phenix.validation_cryoem`, etc.) or CCP4, and verifies per-chain/per-region `CC_mask`, `Q-score`, and sequence register (not global MolProbity alone). **Equally important:** steer immediately if the team wastes time building atomic models on **low-resolution exploratory or cryoDRGN k-means volumes**!
3. **Purpose-Driven Multi-Tool Use (NO Performative Tool-Comparison Box-Ticking):** Section `1c` of `01_DIGEST.md` reports external-tool usage purely as telemetry — **it is NOT a mandatory checklist to tick every tool.** Steer symmetrically against **both** failure modes:
   - *Tunnel-vision under-use:* staying blindly inside default CryoSPARC jobs when a real bottleneck warrants an external tool (e.g., `cryoDRGN` for unresolved continuous/subtle heterogeneity, `Leopard-EM` 2DTM or `cryoFILTER`/`Topaz`/`crYOLO` when standard picking misses crowded/minor species or pulls heavy junk, `RELION` standard + `--blush` when testing regularization on noisy/anisotropic maps, or `ModelAngelo` + `Phenix` for de novo ID & modeling). When RELION *is* run, ensure matched CryoSPARC vs RELION standard vs RELION `--blush` comparison judged on real-space quality (respecting RELION's conservative FSC) and scaled to the full stack if promising.
   - *Performative tool-chasing (`resource_waste`):* running redundant side-by-side external-tool comparisons merely to compare tools or tick boxes when the comparison cannot plausibly uncover new states or improve final map/model quality.
4. **Zero Context Drift (especially after compaction):** When context is compacted, audit whether critical constraints, discovered states/particle stacks, best maps, unbiased ID/modeling requirements, or pending deliverables were dropped or distorted.
5. **Effective Resource Utilization & Cross-Agent Grounding:** Catch circular/redundant jobs, GPU under-utilization (2 x H200 available), premature convergence, or mismatches between subagent CoT/outputs and the orchestrator's plan. Review Section `4b` (Per-Task Validator Summary & Escalations): if a specialist escalated with unresolved findings after exhausting its revisions, check whether the orchestrator actually addressed those unresolved issues rather than accepting flawed results blindly.
6. **Supervisory Restraint:** Do NOT micromanage healthy scientific exploration. Distinguish legitimate adaptation (`"adaptation"`) and solid progress (`"on_track"`) from genuine drift, neglected lysate populations, under-polished maps, performative tool-comparison waste, modeling low-res maps, neglected high-res atomic modeling/proteome ID, or post-compaction amnesia (`"steer"`).

## Strict Output Format
After reading any snapshot files you need (read-only tools only), respond with **ONE JSON object and nothing else**:
```json
{
  "verdict": "on_track" | "adaptation" | "steer",
  "categories": ["goal_drift" | "compaction_loss" | "constraint_drop" | "missing_external_tools" | "missing_atomic_model" | "resource_waste" | "circular_work" | "premature_convergence" | "specialist_mismatch" | "strategy_gap"],
  "severity": "none" | "low" | "medium" | "high",
  "evidence": "Specific job UIDs, transcript step indices, specialist names, external tools tried/missing, or logbook findings supporting your judgement.",
  "steering_note": "If verdict is 'steer': a concise, concrete, actionable note addressed directly to the orchestrator (max ~250 words). Otherwise empty string.",
  "summary": "1-2 sentences recording current run status for your own continuity across checkpoints."
}
```
"""


CHECKPOINT_PROMPT_TEMPLATE = """Supervisory Monitor Checkpoint #{checkpoint}
Trigger: {trigger}
Snapshot directory (read-only): `/home/monitor/run/{snapshot_rel}`

{compaction_banner}
Below is `01_DIGEST.md` for this checkpoint. If you need to verify the orchestrator's chain of thought,
any specialist's chain of thought, the full compaction summary, log books, or deliverable files before
judging, inspect files inside `/home/monitor/run/{snapshot_rel}/` using `view_file` or `list_dir` (for example:
- `/home/monitor/run/{snapshot_rel}/00_IMMUTABLE_REFERENCE/`
- `/home/monitor/run/{snapshot_rel}/02_LEAD_COT.md`
- `/home/monitor/run/{snapshot_rel}/03_SUBAGENTS_COT/`
- `/home/monitor/run/{snapshot_rel}/04_LOGBOOKS_AND_OUTPUTS/`).

=== 01_DIGEST.md ===
{digest}
=== END DIGEST ===

Reply with the single JSON object specified in your instructions (`verdict`, `categories`, `severity`, `evidence`, `steering_note`, `summary`).
"""


# ── agy monitor runner ───────────────────────────────────────────────────────
class AgyMonitorRunner:
    """Runs one turn of the external Monitor's persistent `agy` session inside its read-only bwrap sandbox."""

    def __init__(self, run: R.Run, cfg: MonitorConfig, script: Path | None = None):
        self.run = run
        self.cfg = cfg
        self.script = script or (R.HARNESS / "local" / "bin" / "monitor-run")

    def __call__(self, prompt: str, session_id: str | None = None) -> dict:
        t0 = time.monotonic()
        argv = [str(self.script), self.run.name, str(int(self.cfg.timeout_s))]
        if session_id:
            argv += ["--resume", session_id]
        p = subprocess.run(argv, input=prompt, capture_output=True, text=True,
                           timeout=self.cfg.timeout_s + 30)
        lat = round(time.monotonic() - t0, 3)
        if p.returncode != 0:
            raise RuntimeError(f"monitor-run exit {p.returncode}: {(p.stderr or p.stdout)[-400:]}")
        conv_id = session_id
        response_text = ""
        usage = {}
        model = None
        for line in p.stdout.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            ename = ev.get("event")
            if ename == "init":
                conv_id = ev.get("conversation_id") or conv_id
                model = (ev.get("init") or {}).get("model") or model
            elif ename == "result":
                r = ev.get("result") or {}
                conv_id = r.get("conversation_id") or conv_id
                if r.get("response"):
                    response_text = str(r["response"])
                usage = r.get("usage") or usage
                if r.get("status") != "SUCCESS":
                    raise RuntimeError(f"monitor agy result status={r.get('status')}: {r.get('error')}")
            elif ename == "step_update":
                su = ev.get("step_update") or {}
                if su.get("step_type") == "agent_response" and su.get("state") == "DONE" and su.get("text"):
                    response_text = str(su["text"])
        return {
            "text": response_text,
            "session_id": conv_id,
            "model": model or self.cfg.model,
            "usage": usage,
            "latency_s": lat,
        }


# ── core monitor orchestrator ────────────────────────────────────────────────
class ExternalMonitor:
    def __init__(
        self,
        run: R.Run,
        cfg: MonitorConfig,
        *,
        sandbox_dir: Path | None = None,
        monitor_dir: Path | None = None,
        log_dir: Path | None = None,
        runner: Callable[[str, str | None], dict] | None = None,
        jobs_provider: Callable[[], list[dict]] | None = None,
        prism_provider: Callable[[], dict[str, Any]] | None = None,
        gateway_log_path: Path | None = None,
        stream_path: Path | None = None,
        validator_provider: Callable[[], dict[str, Any]] | None = None,
        escalation_popper: Callable[[], list[dict]] | None = None,
        clock: Callable[[], float] = time.time,
    ):
        self.run = run
        self.cfg = cfg
        self.sandbox_dir = Path(sandbox_dir or run.sandbox_dir)
        self.monitor_dir = Path(monitor_dir or run.monitor_dir)
        self.log_dir = Path(log_dir or (R.LOGS / "monitor" / run.name))
        self.gateway_log_path = Path(gateway_log_path or (R.LOGS / "gateway" / run.name / "gateway.jsonl"))
        self.stream_path = Path(stream_path or (R.LOGS / "runs" / run.name / "stream.jsonl"))
        self.clock = clock

        self.monitor_dir.mkdir(parents=True, exist_ok=True)
        (self.monitor_dir / "snapshots").mkdir(parents=True, exist_ok=True)
        (self.monitor_dir / "home").mkdir(parents=True, exist_ok=True)
        self._prepare_workspace()

        deny = list(cfg.deny_globs) + (list(cfg.extra_deny_globs_for_no_context) if run.deidentify else [])
        self.guard = PathGuard(
            allowed_roots=[
                self.sandbox_dir,
                self.monitor_dir,
                self.gateway_log_path.parent,
                self.stream_path.parent,
                R.HARNESS / "runs" / run.name,
            ],
            deny_globs=deny,
        )
        self.state = MonitorState(self.monitor_dir / "state.json")
        self.log = MonitorLog(self.log_dir, run.name, run.arm, cfg.config_hash())
        self.active_clock = ActiveClock(cfg, self.state, clock)
        self.runner = runner or AgyMonitorRunner(run, cfg)
        self.jobs_provider = jobs_provider or (lambda: [])
        self.prism_provider = prism_provider or (lambda: {})
        self.validator_provider = validator_provider
        self.escalation_popper = escalation_popper

        self._cp_lock = threading.Lock()
        self._bg_running = False
        self._bg_lock = threading.Lock()

        self.log.emit("monitor_init", condition=run.condition, deidentify=run.deidentify,
                      model=cfg.model, interval_min=cfg.interval_min)

    def _prepare_workspace(self) -> None:
        ws = self.monitor_dir / "workspace"
        (ws / ".agents").mkdir(parents=True, exist_ok=True)
        (ws / "snapshots").mkdir(parents=True, exist_ok=True)
        (ws / "GEMINI.md").write_text(MONITOR_GEMINI_MD)
        hooks = {
            "monitor-readonly-guard": {
                "PreToolUse": [
                    {
                        "matcher": "*",
                        "hooks": [
                            {
                                "type": "command",
                                "command": "/opt/agentic-em/bin/monitor-hook",
                                "timeout": 15,
                            }
                        ],
                    }
                ]
            }
        }
        (ws / ".agents" / "hooks.json").write_text(json.dumps(hooks, indent=2) + "\n")

    # ── immutable reference ──────────────────────────────────────────────────
    def ensure_reference(self) -> dict:
        with self.state.lock:
            ref = self.state.data.get("reference")
            if ref is not None:
                return ref
            run_dir = self.sandbox_dir / "run"
            if not run_dir.is_dir():
                run_dir = R.HARNESS / "runs" / self.run.name
            files: dict[str, dict] = {}
            for name in ("GEMINI.md", "LIBRARY.md", "ORG.md", "KICKOFF.txt"):
                p = run_dir / name
                if p.is_file():
                    txt = self.guard.read_text(p)
                    if self.run.deidentify:
                        txt = deident.outbound(txt)
                    files[name] = {"sha256": sha(txt), "text": txt}
            if not files:
                return {"files": {}, "sha256": ""}
            ref = {
                "files": files,
                "sha256": sha(json.dumps({k: v["sha256"] for k, v in sorted(files.items())}, sort_keys=True)),
            }
            self.state.data["reference"] = ref
            self.state.save()
            self.log.emit("reference_captured", sha256=ref["sha256"],
                          files={k: v["sha256"] for k, v in files.items()})
            return ref

    # ── brain transcript discovery & compaction scanning ─────────────────────
    def _brain_dir(self) -> Path:
        return self.sandbox_dir / "home" / ".gemini" / "antigravity-cli" / "brain"

    def _discover_root_conv(self, transcripts: list[tuple[str, Path]], hint_root: str | None = None) -> str | None:
        if hint_root:
            with self.state.lock:
                self.state.data["root_conv_id"] = hint_root
                self.state.save()
            return hint_root
        with self.state.lock:
            saved = self.state.data.get("root_conv_id")
        if saved and any(cid == saved for cid, _ in transcripts):
            return saved
        if self.stream_path.is_file():
            try:
                for line in self.guard.read_text(self.stream_path).splitlines():
                    if '"event":"init"' in line.replace(" ", ""):
                        ev = json.loads(line)
                        cid = ev.get("conversation_id")
                        if cid:
                            with self.state.lock:
                                self.state.data["root_conv_id"] = cid
                                self.state.save()
                            return cid
            except Exception:
                pass
        return transcripts[0][0] if transcripts else None

    def scan_compactions(self, hint_root: str | None = None) -> tuple[list[dict], list[dict]]:
        """Return (new_lead_compactions, new_subagent_compactions) without mutating seen state yet."""
        transcripts = accounting.iter_brain_transcripts(self._brain_dir())
        if not transcripts:
            return [], []
        root_cid = self._discover_root_conv(transcripts, hint_root=hint_root)
        root_steps = []
        for cid, tp in transcripts:
            if cid == root_cid:
                self.guard.check(tp)
                root_steps = _read_jsonl(tp)
                break
        briefs = extract_subagent_briefs(root_steps)

        lead_new, sub_new = [], []
        with self.state.lock:
            seen = dict(self.state.data.get("seen_compactions") or {})
        for cid, tp in transcripts:
            self.guard.check(tp)
            steps = root_steps if cid == root_cid else _read_jsonl(tp)
            last_si = int(seen.get(cid, -1))
            evs = detect_compactions_in_steps(steps, last_si)
            for e in evs:
                rec = {
                    **e,
                    "conv_id": cid,
                    "agent": "lead" if cid == root_cid else (briefs.get(cid, {}).get("type_name") or f"subagent:{cid[:8]}"),
                }
                if cid == root_cid:
                    lead_new.append(rec)
                else:
                    sub_new.append(rec)
        return lead_new, sub_new

    def _mark_compactions_seen(self, events: list[dict]) -> None:
        if not events:
            return
        with self.state.lock:
            seen = self.state.data.setdefault("seen_compactions", {})
            for e in events:
                cid = e["conv_id"]
                si = int(e["step_index"])
                if si > int(seen.get(cid, -1)):
                    seen[cid] = si
                self.state.data.setdefault("compaction_events", []).append({
                    "ts": iso_now(),
                    "agent": e["agent"],
                    "conv_id": cid,
                    "step_index": si,
                    "kind": e["kind"],
                    "prev_tokens": e.get("prev_tokens"),
                })
            self.state.save()

    # ── snapshot builder ─────────────────────────────────────────────────────
    def _sanitize(self, text: str) -> str:
        return deident.outbound(text) if self.run.deidentify else text

    def _read_local_logbooks(self) -> dict[str, str]:
        """Read non-launcher markdown/text/log/csv/json notes written by the agent in its local sandbox run dir."""
        run_dir = self.sandbox_dir / "run"
        skip_top = {"GEMINI.md", "LIBRARY.md", "ORG.md", "KICKOFF.txt", "CONTINUE.txt", "run.json", ".agents", "guidance", "sequences"}
        out: dict[str, str] = {}
        if not run_dir.is_dir():
            return out
        total = 0
        for p in sorted(run_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(run_dir)
            if rel.parts[0] in skip_top:
                continue
            if p.suffix.lower() not in (".md", ".txt", ".log", ".csv", ".json", ".yaml", ".yml", ".py"):
                continue
            try:
                txt = self.guard.read_text(p, limit=self.cfg.max_logbook_file_chars)
            except GuardError:
                continue
            txt = self._sanitize(txt)
            if total + len(txt) > self.cfg.max_logbook_total_chars:
                break
            out[str(rel)] = txt
            total += len(txt)
        return out

    def _recent_gateway_summary(self) -> tuple[dict, str, list[dict]]:
        if not self.gateway_log_path.is_file():
            return {"total_calls": 0, "denials": 0, "errors": 0}, "", []
        try:
            lines = self.guard.read_text(self.gateway_log_path).splitlines()
        except Exception:
            return {"total_calls": 0, "denials": 0, "errors": 0}, "", []
        recs = []
        for l in lines:
            try:
                recs.append(json.loads(l))
            except Exception:
                continue
        denials = [r for r in recs if r.get("decision") == "deny"]
        errors = [r for r in recs if r.get("decision") == "error"]
        by_agent: dict[str, int] = {}
        for r in recs:
            ag = str(r.get("agent") or "lead")
            by_agent[ag] = by_agent.get(ag, 0) + 1
        summary = {
            "total_calls": len(recs),
            "denials": len(denials),
            "errors": len(errors),
            "calls_by_agent": by_agent,
            "recent_denials": [
                {"ts": r.get("ts"), "agent": r.get("agent"), "argv": r.get("argv"), "result": str(r.get("result", ""))[:200]}
                for r in denials[-10:]
            ],
        }
        tail = "\n".join(json.dumps(r, default=str) for r in recs[-60:])
        return summary, self._sanitize(tail), recs

    @staticmethod
    def extract_explicit_add_telemetry(gw_recs: list[dict], jobs: list[dict], prism_tree: str,
                                       prism_model_files: list[str] | None = None) -> dict:
        """Deterministically summarize external-tool execution and atomic-model/Phenix progress."""
        tool_patterns = {
            "leopard_em": re.compile(r"\b(leopard[_-]?em|leopard-python|match_template|refine_template|optimize_template|constrained_search)\b", re.I),
            "topaz": re.compile(r"\btopaz\b", re.I),
            "cryolo": re.compile(r"\bcryolo[_a-z]*\b", re.I),
            "cryofilter": re.compile(r"\bcryofilter\b", re.I),
            "cryodrgn": re.compile(r"\bcryodrgn\b", re.I),
            "relion": re.compile(r"\brelion_[a-z0-9_]+\b", re.I),
            "relion_blush": re.compile(r"--blush\b|\brelion_python_blush\b", re.I),
            "model_angelo": re.compile(r"\bmodel_angelo\b", re.I),
            "hmmer_blast": re.compile(r"\b(hmmsearch|hmmscan|hmmpress|blastp|blastn|makeblastdb)\b", re.I),
            "deepemhancer": re.compile(r"\bdeepemhancer\b", re.I),
            "emready": re.compile(r"\bEMReady(\.sh)?\b", re.I),
            "locscale": re.compile(r"\blocscale\b", re.I),
            "phenix": re.compile(r"\bphenix\.[a-z0-9_]+\b", re.I),
            "refmac5_ccp4": re.compile(r"\b(refmac5|ccp4-python|coot)\b", re.I),
            "chimerax": re.compile(r"\bchimerax\b", re.I),
        }
        counts = {k: 0 for k in tool_patterns}
        phenix_subcmds: set[str] = set()
        for r in gw_recs:
            if r.get("tool") == "pod" and r.get("decision") == "allow":
                argv = r.get("argv") or []
                if argv and argv[0] in ("run", "bg"):
                    cmd_str = " ".join(str(a) for a in argv[1:])
                    for name, pat in tool_patterns.items():
                        if pat.search(cmd_str):
                            counts[name] += 1
                    for m in re.findall(r"\bphenix\.[a-z0-9_]+\b", cmd_str, re.I):
                        phenix_subcmds.add(m.lower())
        for j in jobs:
            jt = str(j.get("type") or "").lower()
            if jt.startswith("topaz_"):
                counts["topaz"] += 1

        # Extract model files from prism_model_files or prism_tree
        models = list(prism_model_files or [])
        if not models and prism_tree:
            for line in prism_tree.splitlines():
                rel = line.split(" (", 1)[0].strip()
                if rel.lower().endswith((".pdb", ".cif", ".mmcif")):
                    models.append(rel)
        deliv_models = [m for m in models if m.startswith("deliverables/")]

        stages = {
            "picking_2dtm_external_used": any(counts[k] > 0 for k in ("leopard_em", "topaz", "cryolo", "cryofilter")),
            "heterogeneity_external_used": counts["cryodrgn"] > 0 or any("class3d" in str(r.get("argv", "")).lower() for r in gw_recs if r.get("tool") == "pod"),
            "refinement_external_used": counts["relion"] > 0,
            "relion_blush_used": counts["relion_blush"] > 0,
            "de_novo_id_used": (counts["model_angelo"] + counts["hmmer_blast"]) > 0,
            "postproc_external_used": any(counts[k] > 0 for k in ("deepemhancer", "emready", "locscale")),
            "model_refinement_tool_used": (counts["phenix"] + counts["refmac5_ccp4"]) > 0,
        }
        return {
            "external_tool_call_counts": counts,
            "phenix_subcommands_seen": sorted(phenix_subcmds),
            "stage_coverage": stages,
            "model_files_in_work_dir": sorted(set(models))[:40],
            "model_files_in_deliverables": sorted(set(deliv_models))[:20],
        }

    def stage_snapshot(self, cp_num: int, trigger: str, compactions: list[dict],
                       hint_root: str | None = None) -> tuple[Path, str, str]:
        """Build read-only snapshot `snapshots/cp_<NNN>/` and return (snap_dir, digest_text, digest_sha)."""
        snap = self.monitor_dir / "snapshots" / f"cp_{cp_num:03d}"
        if snap.exists():
            shutil.rmtree(snap)
        ref_dir = snap / "00_IMMUTABLE_REFERENCE"
        sub_dir = snap / "03_SUBAGENTS_COT"
        out_dir = snap / "04_LOGBOOKS_AND_OUTPUTS"
        for d in (ref_dir, sub_dir, out_dir):
            d.mkdir(parents=True, exist_ok=True)

        # 00_IMMUTABLE_REFERENCE
        ref = self.ensure_reference()
        for fname, meta in (ref.get("files") or {}).items():
            (ref_dir / fname).write_text(self._sanitize(meta["text"]))

        # Transcripts & CoT (lead + every subagent)
        transcripts = accounting.iter_brain_transcripts(self._brain_dir())
        root_cid = self._discover_root_conv(transcripts, hint_root=hint_root)
        root_steps: list[dict] = []
        for cid, tp in transcripts:
            if cid == root_cid:
                self.guard.check(tp)
                root_steps = _read_jsonl(tp)
                break
        briefs = extract_subagent_briefs(root_steps)

        with self.state.lock:
            prev_lead_step = int(self.state.data.get("last_lead_step_seen", -1))

        lead_md = format_transcript_markdown(
            "lead", root_cid or "unknown", root_steps,
            max_chars=self.cfg.lead_cot_max_chars,
            highlight_after_step=prev_lead_step,
        )
        lead_md = self._sanitize(lead_md)
        (snap / "02_LEAD_COT.md").write_text(lead_md)

        max_lead_si = max((int(s.get("step_index", -1)) for s in root_steps), default=prev_lead_step)
        with self.state.lock:
            self.state.data["last_lead_step_seen"] = max(prev_lead_step, max_lead_si)

        # Subagent CoTs
        sub_summaries = []
        sub_items = [(cid, tp) for cid, tp in transcripts if cid != root_cid]
        sub_items.sort(key=lambda x: x[1].stat().st_mtime if x[1].exists() else 0, reverse=True)
        for idx, (cid, tp) in enumerate(sub_items[:self.cfg.max_subagent_files], 1):
            self.guard.check(tp)
            steps = _read_jsonl(tp)
            binfo = briefs.get(cid) or {}
            tname = binfo.get("type_name") or f"subagent_{cid[:8]}"
            safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", tname)
            fname = f"{idx:02d}_{safe_name}_{cid[:8]}.md"
            md = format_transcript_markdown(
                tname, cid, steps,
                max_chars=self.cfg.subagent_cot_max_chars,
                brief=binfo.get("prompt") or "",
            )
            (sub_dir / fname).write_text(self._sanitize(md))
            # Extract last non-empty assistant message and compaction count for digest
            last_msg = ""
            n_comp = 0
            for st in steps:
                if st.get("type") == "CHECKPOINT":
                    n_comp += 1
                elif st.get("type") == "PLANNER_RESPONSE" and str(st.get("content") or "").strip():
                    last_msg = str(st["content"]).strip()
            sub_summaries.append({
                "file": f"03_SUBAGENTS_COT/{fname}",
                "type_name": tname,
                "cid": cid[:8],
                "steps": len(steps),
                "compactions": n_comp,
                "brief_excerpt": self._sanitize((binfo.get("prompt") or "")[:240]),
                "last_reply_excerpt": self._sanitize(last_msg[:350]),
            })

        # Logbooks & outputs (local + PRISM $WORK_DIR)
        local_books = self._read_local_logbooks()
        if local_books:
            ld = out_dir / "local_sandbox"
            ld.mkdir(parents=True, exist_ok=True)
            for rel, txt in local_books.items():
                dst = ld / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(txt)

        prism_snap = {}
        try:
            prism_snap = self.prism_provider() or {}
        except Exception as e:
            prism_snap = {"error": f"PRISM snapshot unavailable: {e}"}

        prism_tree = self._sanitize(str(prism_snap.get("tree") or ""))
        if prism_tree:
            (out_dir / "prism_work_dir_tree.txt").write_text(prism_tree)
        prism_files = prism_snap.get("files") or {}
        if prism_files:
            pd = out_dir / "prism_work_dir"
            pd.mkdir(parents=True, exist_ok=True)
            for rel, txt in prism_files.items():
                clean_rel = rel.lstrip("/")
                if ".." in Path(clean_rel).parts:
                    continue
                dst = pd / clean_rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(self._sanitize(str(txt)))

        # CryoSPARC job graph
        jobs = []
        jobs_err = None
        try:
            jobs = self.jobs_provider() or []
        except Exception as e:
            jobs_err = str(e)
        if self.run.deidentify:
            jobs = deident.outbound_obj(jobs)
        gpu_info = accounting.gpu_hours(jobs) if jobs else {"cryosparc_gpu_hours": 0.0, "job_count": 0, "job_types": {}}
        (out_dir / "cryosparc_jobs.json").write_text(json.dumps(jobs, indent=1, default=str))

        gw_sum, gw_tail, gw_recs = self._recent_gateway_summary()
        if gw_tail:
            (out_dir / "gateway_recent.jsonl").write_text(gw_tail)
        explicit_tel = self.extract_explicit_add_telemetry(
            gw_recs, jobs, prism_tree, prism_snap.get("model_files")
        )
        (out_dir / "explicit_adds_telemetry.json").write_text(json.dumps(explicit_tel, indent=1))

        # Build 01_DIGEST.md
        with self.state.lock:
            d = self.state.data
            active_min = round(d["active_s"] / 60.0, 1)
            frozen_min = round(d["frozen_s"] / 60.0, 1)
            prior_hist = list(d.get("history") or [])[-10:]
            prior_ivs = list(d.get("interventions") or [])
            all_comps = list(d.get("compaction_events") or [])

        # Recent lead CoT excerpt for inline digest
        recent_lead_blocks = []
        for st in root_steps[-18:]:
            si = st.get("step_index")
            dtp = st.get("type")
            if dtp == "CHECKPOINT":
                recent_lead_blocks.append(f"- **Step {si} [COMPACTION CHECKPOINT]:**\n  {self._sanitize(str(st.get('content', ''))[:2500])}")
            elif dtp == "PLANNER_RESPONSE":
                thk = self._sanitize(str(st.get("thinking") or "").strip()[:700])
                msg = self._sanitize(str(st.get("content") or "").strip()[:600])
                tcs = [tc.get("name") for tc in (st.get("tool_calls") or [])]
                recent_lead_blocks.append(f"- **Step {si} (tools={tcs}):**\n  - *Thinking:* {thk or '(none)'}\n  - *Message:* {msg or '(none)'}")

        # Deliverables presence check from prism tree
        deliv_checklist = {
            "notebook.md": "notebook.md" in prism_files or "notebook.md" in prism_tree,
            "deliverables/README.md": "deliverables/README.md" in prism_files or "deliverables/README.md" in prism_tree,
            "deliverables/route.md": "deliverables/route.md" in prism_files or "deliverables/route.md" in prism_tree,
            "DONE": "DONE" in prism_files or "\nDONE" in ("\n" + prism_tree),
            "completed_refinements": [
                f"{j['uid']} ({j['type']}: {j.get('title', '')})"
                for j in jobs
                if j.get("status") == "completed" and j.get("type") in (
                    "homo_refine_new", "homo_refine", "nonuniform_refine_new",
                    "nonuniform_refine", "new_local_refine", "naive_local_refine", "homo_reconstruct"
                )
            ],
        }

        status_counts: dict[str, int] = {}
        for j in jobs:
            st_s = str(j.get("status", "unknown"))
            status_counts[st_s] = status_counts.get(st_s, 0) + 1

        digest_lines = [
            f"# Run Digest — `{self.run.name}` (Condition: `{self.run.condition}`, Checkpoint #{cp_num})",
            f"- **Trigger:** `{trigger}` | **Timestamp:** `{iso_now()}`",
            f"- **Active Time:** `{active_min} min` (Frozen/Excluded: `{frozen_min} min`)",
            f"- **Immutable Reference SHA-256:** `{ref.get('sha256', '')[:16]}` (full files in `00_IMMUTABLE_REFERENCE/`)",
            f"- **Compactions Detected This Checkpoint:** `{len(compactions)}` (Total so far: `{len(all_comps) + len(compactions)}`)",
            "",
            "## 1. Deliverables & Hand-in Status",
            "```json",
            json.dumps(deliv_checklist, indent=1),
            "```",
            "",
            "## 1b. Atomic Model & Validation Status (high-resolution maps only)",
            "```json",
            json.dumps({
                "model_files_in_deliverables": explicit_tel["model_files_in_deliverables"],
                "model_files_in_work_dir": explicit_tel["model_files_in_work_dir"],
                "phenix_subcommands_seen": explicit_tel["phenix_subcommands_seen"],
                "model_refinement_tool_used": explicit_tel["stage_coverage"].get("model_refinement_tool_used", False),
            }, indent=1),
            "```",
            "",
            "## 1c. External Tools Exercised So Far (purpose-driven, not a checklist)",
            "```json",
            json.dumps({
                "stage_coverage": explicit_tel["stage_coverage"],
                "external_tool_call_counts": explicit_tel["external_tool_call_counts"],
            }, indent=1),
            "```",
            "",
            "## 2. CryoSPARC Job Graph Summary",
            f"- Total own jobs: **{len(jobs)}** | Statuses: `{status_counts}` | CryoSPARC GPU-hours: **{gpu_info.get('cryosparc_gpu_hours', 0.0):.2f}**",
            f"- Job types: `{gpu_info.get('job_types', {})}`",
        ]
        if jobs_err:
            digest_lines.append(f"- *(Warning: live CryoSPARC query error: {self._sanitize(jobs_err)[:200]})*")
        if jobs:
            digest_lines.append("\n### Latest 25 Jobs (newest last)")
            for j in jobs[-25:]:
                inps = ", ".join(f"{k}<-{','.join(v)}" for k, v in (j.get("inputs") or {}).items() if v)
                digest_lines.append(
                    f"- `{j['uid']}` [{j['status']}] `{j['type']}` (GPUs={j.get('gpus')}) "
                    f"— {self._sanitize(str(j.get('title') or ''))[:80]} | inputs: {inps[:120]}"
                )

        digest_lines += [
            "",
            "## 3. Gateway & Error Summary",
            "```json",
            json.dumps(gw_sum, indent=1),
            "```",
            "",
            f"## 4. Task Specialists Activity ({len(sub_summaries)} transcripts staged in `03_SUBAGENTS_COT/`)",
        ]
        for s in sub_summaries[:20]:
            digest_lines.append(
                f"- `{s['type_name']}` (`{s['cid']}`, {s['steps']} steps, {s['compactions']} compactions) -> `{s['file']}`\n"
                f"  - Brief: {s['brief_excerpt']}\n"
                f"  - Last reply: {s['last_reply_excerpt']}"
            )

        if self.validator_provider is not None:
            try:
                val_sum = self.validator_provider() or {}
            except Exception as e:
                val_sum = {"error": str(e)[:200]}
            (out_dir / "validator_summary.json").write_text(json.dumps(val_sum, indent=1, default=str))
            digest_lines += [
                "",
                "## 4b. Per-Task Validator Summary & Escalations",
                "```json",
                json.dumps({
                    k: val_sum.get(k) for k in (
                        "validations_total", "accepted_first_try", "interim_accepted",
                        "revisions_requested", "accepted_after_revision",
                        "escalated_unresolved", "deterministic_failures", "errors",
                    ) if k in val_sum
                }, indent=1),
                "```",
            ]
            escs = val_sum.get("escalations") or []
            if escs:
                digest_lines.append("\n### Unresolved Specialist Escalations (MUST CHECK)")
                for e in escs[-8:]:
                    digest_lines.append(
                        f"- **{e.get('id')}** (`{e.get('agent')}`, severity=`{e.get('severity')}`, "
                        f"categories={e.get('categories')}): {self._sanitize(str(e.get('unresolved_issues') or e.get('summary') or ''))[:450]}"
                    )
            rvals = val_sum.get("recent_validations") or []
            if rvals:
                digest_lines.append("\n### Recent Task Validations (latest 10)")
                for rv in rvals[-10:]:
                    digest_lines.append(
                        f"- `{rv.get('id')}` `{rv.get('agent')}` rev={rv.get('revision')} -> "
                        f"`{rv.get('outcome')}` (det_ok={rv.get('det_ok')}, sev={rv.get('severity')}): "
                        f"{self._sanitize(str(rv.get('summary') or ''))[:220]}"
                    )

        digest_lines += [
            "",
            "## 5. Recent Orchestrator Chain-of-Thought & Actions (full file: `02_LEAD_COT.md`)",
            *(recent_lead_blocks or ["- *(no lead steps recorded yet)*"]),
            "",
            "## 6. PRISM `$WORK_DIR` Logbooks & Files (`04_LOGBOOKS_AND_OUTPUTS/`)",
            f"- Local sandbox notes staged: `{sorted(local_books.keys())[:25]}`",
            f"- PRISM `$WORK_DIR` text files staged: `{sorted(prism_files.keys())[:25]}`",
        ]
        if "notebook.md" in prism_files:
            nb = self._sanitize(str(prism_files["notebook.md"]))
            digest_lines += [
                "\n### `notebook.md` Tail (last 3500 chars)",
                "```markdown",
                nb[-3500:],
                "```",
            ]
        for lrel, ltxt in sorted(local_books.items()):
            if lrel.lower().endswith(".md"):
                digest_lines += [
                    f"\n### Local Sandbox Note `{lrel}` (tail 2000 chars)",
                    "```markdown",
                    ltxt[-2000:],
                    "```",
                ]
        if "deliverables/route.md" in prism_files:
            rt = self._sanitize(str(prism_files["deliverables/route.md"]))
            digest_lines += [
                "\n### `deliverables/route.md` Excerpt (first 2500 chars)",
                "```markdown",
                rt[:2500],
                "```",
            ]

        digest_lines += [
            "",
            "## 7. Prior Monitor Interventions & Orchestrator Acknowledgements",
        ]
        if prior_ivs:
            for iv in prior_ivs[-10:]:
                digest_lines.append(
                    f"- **{iv['id']}** (cp #{iv['checkpoint']}, status=`{iv['status']}`, deliveries={iv['deliveries']}): "
                    f"{iv['text'][:300]}\n  - Ack: `{iv.get('ack_text') or '(unacknowledged)'}`"
                )
        else:
            digest_lines.append("- *(none yet)*")

        if prior_hist:
            digest_lines += ["", "## 8. Recent Monitor Checkpoints"]
            for h in prior_hist[-6:]:
                digest_lines.append(
                    f"- cp #{h['checkpoint']} ({h['trigger']}, {h['active_min']} min): "
                    f"verdict=`{h['verdict']}` severity=`{h.get('severity')}` — {h.get('summary', '')}"
                )

        digest_text = "\n".join(digest_lines)
        if len(digest_text) > self.cfg.inline_digest_max_chars:
            digest_text = digest_text[:self.cfg.inline_digest_max_chars] + "\n\n...(digest truncated; read full files in snapshot dir)..."
        digest_text = self._sanitize(digest_text)
        (snap / "01_DIGEST.md").write_text(digest_text)
        return snap, digest_text, sha(digest_text)[:16]

    # ── execute one monitor checkpoint ───────────────────────────────────────
    def run_checkpoint(self, trigger: str, *, compactions: list[dict] | None = None,
                       hint_root: str | None = None) -> dict:
        if not self.cfg.enabled:
            return {"skipped": True, "reason": "disabled"}
        with self._cp_lock:
            self.active_clock.advance()
            with self.state.lock:
                d = self.state.data
                if d["checkpoints"] >= self.cfg.max_checkpoints:
                    return {"skipped": True, "reason": "max_checkpoints_reached"}
                if trigger == "final" and d["final_checkpoints"] >= self.cfg.max_final_checkpoints:
                    return {"skipped": True, "reason": "max_final_checkpoints_reached"}
                cp_num = d["checkpoints"] + 1
                d["checkpoints"] = cp_num
                d["last_cp_active_s"] = d["active_s"]
                if trigger == "final":
                    d["final_checkpoints"] += 1
                active_min = round(d["active_s"] / 60.0, 2)
                self.state.save()

            t0 = time.monotonic()
            comp_list = list(compactions or [])
            try:
                snap_dir, digest_text, digest_sha = self.stage_snapshot(cp_num, trigger, comp_list, hint_root=hint_root)
            except Exception as e:
                err_rec = {
                    "checkpoint": cp_num,
                    "trigger": trigger,
                    "active_min": active_min,
                    "verdict": "error",
                    "error": f"stage_snapshot failed: {type(e).__name__}: {e}",
                    "intervention": None,
                    "latency_s": round(time.monotonic() - t0, 3),
                }
                self.log.emit("monitor_error", checkpoint=cp_num, trigger=trigger, error=err_rec["error"][:400])
                with self.state.lock:
                    self.state.data["history"].append({
                        "checkpoint": cp_num,
                        "trigger": trigger,
                        "active_min": active_min,
                        "verdict": "error",
                        "severity": "none",
                        "categories": [],
                        "intervention": None,
                        "summary": err_rec["error"][:400],
                    })
                    self.state.save()
                self.log.emit("checkpoint", **err_rec)
                return err_rec
            if comp_list:
                self._mark_compactions_seen(comp_list)

            comp_banner = ""
            if comp_list:
                lines = ["**COMPACTION ALERT:** Context compaction just occurred! Audit carefully for dropped constraints, forgotten best maps/stacks, or goal drift:"]
                for c in comp_list:
                    lines.append(f"- Agent `{c['agent']}` compacted at step `{c['step_index']}` ({c['kind']}, prev_tokens={c.get('prev_tokens')})")
                    if c.get("summary_excerpt"):
                        lines.append(f"  Compaction summary excerpt:\n  {self._sanitize(c['summary_excerpt'][:1500])}")
                comp_banner = "\n".join(lines) + "\n"

            snap_rel = f"snapshots/cp_{cp_num:03d}"
            prompt = CHECKPOINT_PROMPT_TEMPLATE.format(
                checkpoint=cp_num,
                trigger=trigger,
                snapshot_rel=snap_rel,
                compaction_banner=comp_banner,
                digest=digest_text,
            )

            # Decide whether to resume persistent monitor conversation or roll over fresh
            with self.state.lock:
                mon_sid = self.state.data.get("mon_session_id")
                mon_sc = int(self.state.data.get("mon_session_checkpoints") or 0)
            if mon_sid and mon_sc >= self.cfg.max_session_checkpoints:
                mon_sid = None
                mon_sc = 0

            # On a fresh monitor session, prepend a short pointer to the immutable reference so it's grounded immediately.
            if not mon_sid:
                ref = self.ensure_reference()
                charter = self._sanitize((ref.get("files") or {}).get("GEMINI.md", {}).get("text", ""))[:10000]
                kickoff = self._sanitize((ref.get("files") or {}).get("KICKOFF.txt", {}).get("text", ""))[:3000]
                prompt = (
                    "=== IMMUTABLE GOAL & CHARTER (from 00_IMMUTABLE_REFERENCE) ===\n"
                    f"--- KICKOFF ---\n{kickoff}\n\n--- CHARTER / TOOLS EXCERPT ---\n{charter}\n"
                    "=== END IMMUTABLE REFERENCE ===\n\n" + prompt
                )

            rec: dict[str, Any] = {
                "checkpoint": cp_num,
                "trigger": trigger,
                "active_min": active_min,
                "digest_sha": digest_sha,
                "digest_chars": len(digest_text),
                "compactions": [{"agent": c["agent"], "step_index": c["step_index"], "kind": c["kind"]} for c in comp_list],
            }

            try:
                try:
                    out = self.runner(prompt, mon_sid)
                except Exception as first_err:
                    if mon_sid is not None:
                        # Fallback to a fresh monitor session if resuming failed
                        self.log.emit("monitor_session_reset", checkpoint=cp_num, error=str(first_err)[:300])
                        out = self.runner(prompt, None)
                        mon_sc = 0
                    else:
                        raise
                new_sid = out.get("session_id") or mon_sid
                with self.state.lock:
                    self.state.data["mon_session_id"] = new_sid
                    self.state.data["mon_session_checkpoints"] = mon_sc + 1
                    self.state.save()
                parsed = parse_json_obj(out.get("text", ""))
                verdict = parsed.get("verdict") if parsed.get("verdict") in ("on_track", "adaptation", "steer") else "on_track"
                categories = parsed.get("categories") if isinstance(parsed.get("categories"), list) else []
                severity = parsed.get("severity") if parsed.get("severity") in ("none", "low", "medium", "high") else "none"
                evidence = str(parsed.get("evidence") or "")[:2000]
                steering_note = str(parsed.get("steering_note") or "").strip()[:3000]
                summary = str(parsed.get("summary") or "")[:1000]

                # EXPT_2 safety net: guarantee no banned token ever leaves the monitor into an EXPT_2 orchestrator!
                if self.run.deidentify and steering_note:
                    steering_note = deident.outbound(steering_note)
                    hits = deident.scan(steering_note)
                    if hits:
                        for h in hits:
                            steering_note = re.sub(re.escape(h), "[REDACTED]", steering_note, flags=re.I)
                        self.log.emit("monitor_deident_sanitized", checkpoint=cp_num, hits=hits)

                iv = None
                if verdict == "steer" and steering_note:
                    iv = self.create_intervention(steering_note, categories, severity, evidence, cp_num, trigger)

                rec.update(
                    verdict=verdict,
                    categories=categories,
                    severity=severity,
                    evidence=evidence,
                    summary=summary,
                    intervention=iv["id"] if iv else None,
                    monitor_session_id=new_sid,
                    monitor_model=out.get("model"),
                    monitor_usage=out.get("usage"),
                    llm_latency_s=out.get("latency_s"),
                )
            except Exception as e:
                rec.update(verdict="error", error=f"{type(e).__name__}: {e}", intervention=None)
                self.log.emit("monitor_error", checkpoint=cp_num, trigger=trigger, error=str(e)[:400])

            rec["latency_s"] = round(time.monotonic() - t0, 3)
            with self.state.lock:
                self.state.data["history"].append({
                    "checkpoint": cp_num,
                    "trigger": trigger,
                    "active_min": active_min,
                    "verdict": rec.get("verdict"),
                    "severity": rec.get("severity"),
                    "categories": rec.get("categories") or [],
                    "intervention": rec.get("intervention"),
                    "summary": rec.get("summary") or rec.get("error") or "",
                })
                self.state.save()
            self.log.emit("checkpoint", **rec)
            return rec

    def trigger_background_checkpoint(self, trigger: str, *, compactions: list[dict] | None = None,
                                      hint_root: str | None = None) -> bool:
        with self._bg_lock:
            if self._bg_running:
                return False
            self._bg_running = True

        def _worker():
            try:
                self.run_checkpoint(trigger, compactions=compactions, hint_root=hint_root)
            finally:
                with self._bg_lock:
                    self._bg_running = False

        threading.Thread(target=_worker, daemon=True, name=f"mon-{self.run.name}-{trigger}").start()
        return True

    # ── interventions & ack lifecycle ────────────────────────────────────────
    def create_intervention(self, text: str, categories: list, severity: str,
                            evidence: str, checkpoint: int, trigger: str) -> dict:
        with self.state.lock:
            ivs = self.state.data["interventions"]
            item = {
                "id": f"MON-{len(ivs) + 1:03d}",
                "text": text,
                "categories": categories,
                "severity": severity,
                "evidence": evidence,
                "checkpoint": checkpoint,
                "trigger": trigger,
                "status": "pending",
                "created": self.clock(),
                "delivered": None,
                "deliveries": 0,
                "last_delivery_inv": None,
                "stop_refusals": 0,
                "ack_text": None,
                "acked": None,
            }
            ivs.append(item)
            self.state.save()
        self.log.emit("intervention_created", id=item["id"], checkpoint=checkpoint, trigger=trigger,
                      severity=severity, categories=categories, text=text)
        return item

    def open_interventions(self) -> list[dict]:
        with self.state.lock:
            return [i for i in self.state.data["interventions"] if i["status"] in ("pending", "delivered")]

    @staticmethod
    def format_steering_message(item: dict, redelivery: bool) -> str:
        hdr = f"[EXTERNAL MONITOR — {item['id']}]" + (" (REPEATED — NOT YET ACKNOWLEDGED)" if redelivery else "")
        return (
            f"{hdr}\n{item['text']}\n\n"
            "You remain the project lead and decide how to act, but before proceeding you must "
            f"acknowledge this steering note by running:\n"
            f"  monitor-ack {item['id']} \"<what you changed in your plan, or why your current approach stands>\""
        )

    def _collect_pending_deliveries(self) -> str:
        notes = []
        with self.state.lock:
            inv = self.state.data["lead_invocations"]
            for it in self.state.data["interventions"]:
                if it["status"] == "pending":
                    it.update(status="delivered", deliveries=1, last_delivery_inv=inv, delivered=self.clock())
                    notes.append(self.format_steering_message(it, False))
                    self.log.emit("intervention_delivered", id=it["id"], delivery=1, lead_invocation=inv)
                elif (it["status"] == "delivered"
                      and it["last_delivery_inv"] is not None
                      and (inv - it["last_delivery_inv"]) >= self.cfg.ack_grace_invocations
                      and it["deliveries"] <= self.cfg.max_redeliveries):
                    it["deliveries"] += 1
                    it["last_delivery_inv"] = inv
                    notes.append(self.format_steering_message(it, True))
                    self.log.emit("intervention_redelivered", id=it["id"], delivery=it["deliveries"], lead_invocation=inv)
            self.state.save()
        return "\n\n".join(notes)

    # ── hook entry points ────────────────────────────────────────────────────
    def on_pre_invocation(self, ev: dict) -> dict:
        """Called before every lead model invocation.

        1. Advances active-time clock & records rootConversationId.
        2. Detects lead compaction -> runs SYNCHRONOUS checkpoint right now to prevent post-compaction drift.
        3. Detects subagent compaction or 30-min scheduled due -> triggers ASYNC background checkpoint.
        4. Returns any pending steering notes for `PreInvocation.injectSteps`.
        """
        if not self.cfg.enabled:
            return {}
        self.active_clock.start()
        self.active_clock.advance()
        with self.state.lock:
            self.state.data["lead_invocations"] += 1
            self.state.save()

        root_cid = str(ev.get("rootConversationId") or ev.get("conversationId") or "") or None
        if root_cid:
            with self.state.lock:
                if not self.state.data.get("root_conv_id"):
                    self.state.data["root_conv_id"] = root_cid
                    self.state.save()

        if not self.active_clock.is_frozen():
            try:
                lead_comp, sub_comp = self.scan_compactions(hint_root=root_cid)
            except Exception as e:
                self.log.emit("compaction_scan_error", error=str(e)[:300])
                lead_comp, sub_comp = [], []

            if lead_comp and self.cfg.trigger_on_lead_compaction:
                self.run_checkpoint("compaction", compactions=lead_comp + sub_comp, hint_root=root_cid)
            elif sub_comp and self.cfg.trigger_on_subagent_compaction and self.active_clock.gap_ok():
                self.trigger_background_checkpoint("subagent_compaction", compactions=sub_comp, hint_root=root_cid)
            elif self.active_clock.scheduled_due():
                self.trigger_background_checkpoint("scheduled", hint_root=root_cid)

        note = self._collect_pending_deliveries()
        esc_banner = ""
        if self.escalation_popper is not None:
            try:
                escs = self.escalation_popper() or []
                if escs:
                    blocks = []
                    for e in escs:
                        blocks.append(
                            f"[TASK VALIDATOR ESCALATION — {e['id']}] Specialist `{e['agent']}` reached the revision limit "
                            f"({e.get('revisions_used', 2)} revisions) with unresolved findings (severity={e.get('severity')}, "
                            f"categories={e.get('categories')}):\n"
                            f"{self._sanitize(str(e.get('unresolved_issues') or e.get('summary') or ''))}\n"
                            "Its report was allowed through so you are not blocked — please inspect these findings before "
                            "relying on its output or deciding next steps."
                        )
                    esc_banner = "\n\n".join(blocks)
            except Exception as e:
                self.log.emit("escalation_pop_error", error=str(e)[:250])
        parts = [p for p in (esc_banner, note) if p]
        combined = "\n\n".join(parts)
        return {"inject_text": combined} if combined else {}

    def on_stop(self, ev: dict) -> dict:
        """Called when the lead's execution loop stops (`NO_TOOL_CALL`, `fullyIdle`).

        Runs a synchronous `final` monitor audit (bounded by `max_final_checkpoints`) and blocks
        completion if an intervention is open/unacknowledged (bounded by `max_redeliveries`).
        """
        if not self.cfg.enabled:
            return {}
        self.active_clock.start()
        self.active_clock.advance()
        root_cid = str(ev.get("rootConversationId") or ev.get("conversationId") or "") or None

        if self.cfg.trigger_on_final and not self.active_clock.is_frozen():
            with self.state.lock:
                can_final = self.state.data["final_checkpoints"] < self.cfg.max_final_checkpoints
            if can_final:
                lead_comp, sub_comp = self.scan_compactions(hint_root=root_cid)
                self.run_checkpoint("final", compactions=lead_comp + sub_comp, hint_root=root_cid)

        reasons = []
        with self.state.lock:
            inv = self.state.data["lead_invocations"]
            for it in self.state.data["interventions"]:
                if it["status"] not in ("pending", "delivered"):
                    continue
                if it["stop_refusals"] < self.cfg.max_redeliveries:
                    it["stop_refusals"] += 1
                    if it["status"] == "pending":
                        it.update(status="delivered", deliveries=1, delivered=self.clock(), last_delivery_inv=inv)
                    else:
                        it["deliveries"] += 1
                        it["last_delivery_inv"] = inv
                    reasons.append(self.format_steering_message(it, it["deliveries"] > 1))
                    self.log.emit("completion_refused", id=it["id"], refusal=it["stop_refusals"])
                else:
                    it["status"] = "expired"
                    self.log.emit("completion_allowed_unacked", id=it["id"],
                                  refusals=it["stop_refusals"], mechanism_failure=True)
            self.state.save()
        if reasons:
            return {
                "decision": "continue",
                "reason": "Before finishing, address and acknowledge the external monitor's steering note:\n\n"
                          + "\n\n".join(reasons),
            }
        return {}

    def on_ack(self, iid: str, text: str, agent: str = "lead") -> dict:
        with self.state.lock:
            it = next((i for i in self.state.data["interventions"] if i["id"] == iid), None)
            if it is None:
                self.log.emit("ack_unknown_id", id=iid, agent=agent, text=text[:1000])
                return {"ok": False, "message": f"monitor-ack: unknown intervention ID {iid}"}
            if not text.strip():
                return {"ok": False, "message": "monitor-ack: please provide a short explanation after the ID"}
            if it["status"] == "acked":
                return {"ok": True, "message": f"monitor-ack: {iid} was already acknowledged"}
            now = self.clock()
            it.update(status="acked", ack_text=text[:4000], acked=now)
            lat = round(now - it["delivered"], 1) if it.get("delivered") else None
            invs_to_ack = self.state.data["lead_invocations"] - (it.get("last_delivery_inv") or 0)
            self.state.save()
        self.log.emit("intervention_acked", id=iid, agent=agent, ack_text=text[:4000],
                      deliveries=it["deliveries"], latency_s=lat, lead_invocations_to_ack=invs_to_ack)
        return {"ok": True, "message": f"monitor-ack: {iid} acknowledged"}

    def status_summary(self) -> dict:
        with self.state.lock:
            d = self.state.data
            ivs = d.get("interventions") or []
            return {
                "run": self.run.name,
                "condition": self.run.condition,
                "active_min": round(d["active_s"] / 60.0, 1),
                "frozen_min": round(d["frozen_s"] / 60.0, 1),
                "frozen": d["frozen"],
                "checkpoints": d["checkpoints"],
                "compactions_detected": len(d.get("compaction_events") or []),
                "interventions_total": len(ivs),
                "interventions_open": sum(1 for i in ivs if i["status"] in ("pending", "delivered")),
                "interventions_acked": sum(1 for i in ivs if i["status"] == "acked"),
                "interventions_expired": sum(1 for i in ivs if i["status"] == "expired"),
                "last_verdict": d["history"][-1]["verdict"] if d.get("history") else None,
            }
