"""Per-Task-Agent Validator engine for EXPT_HET1 (deterministic checks + read-only LLM validator).

Intercepts every specialist `send_message` to the project lead via `PreToolUse` BEFORE delivery
(plus a lightweight `Stop` fallback if a specialist exits without sending an accepted report).

Design invariants:
  1. Pure Antigravity CLI (`agy` 1.5.25) + `gemini-4-neon-high` running in its own read-only bwrap
     sandbox (`validator-run` + `monitor-hook` + dedicated egress socket `v-<run>.sock`).
     Cannot execute CryoSPARC jobs, run shell commands, or mutate any files.
  2. Two-stage validation on every specialist handoff:
       - Stage 1 (deterministic, <2s): verify referenced CryoSPARC job UIDs/statuses against live
         broker records, verify claimed `deliverables/` & `$WORK_DIR` file existence/non-zero size
         against live PRISM tree, scan for no_context banned tokens, and check basic report grounding.
       - Stage 2 (independent LLM): inspect specialist's exact lead brief(s), proposed report,
         Stage 1 deterministic check results, specialist CoT (`thinking` + tool calls/outputs),
         and relevant workspace files under a domain-general cryo-EM validation rubric (strictly
         blind to ground truth).
  3. Bounded blocking gate:
       - Legitimate interim progress/blocker pings (`is_interim=true`) are accepted immediately
         without consuming revision budget (unless they contain fabricated job UIDs / false claims).
       - Task completion reports with genuine gaps or methodological errors are blocked via
         `PreToolUse` `{"decision": "deny", "reason": ...}` BEFORE reaching the lead, up to
         `max_revisions = 2` revisions per lead-assigned task turn.
       - If still unresolved after `max_revisions` revisions, the 3rd attempt is ALLOWED through
         (`escalate`) AND the exact unresolved findings are surfaced immediately to the lead (via
         next lead `PreInvocation`) AND to the External Orchestrator Monitor (in `01_DIGEST.md`).
  4. Never stalls or deadlocks: always fails open (`allow`) on validator crash, timeout, or cap.
  5. Enforces PathGuard and no_context de-identification on every staged input and every feedback note.
"""
from __future__ import annotations

import dataclasses as dc
import datetime as dt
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
from .monitor_core import (
    GuardError,
    PathGuard,
    _read_jsonl,
    extract_subagent_briefs,
    format_transcript_markdown,
    iso_now,
    parse_json_obj,
    sha,
)

JOB_UID_RE = re.compile(r"\b(J\d{1,5})\b")
DELIV_PATH_RE = re.compile(r"(?<![A-Za-z0-9_./-])(deliverables/[A-Za-z0-9_./-]+\.[A-Za-z0-9]{1,8})")
ABS_WORK_PATH_RE_TMPL = r"(?:(?:\$WORK_DIR|{work_dir})/([A-Za-z0-9_./-]+\.[A-Za-z0-9]{{1,8}}))"

SUCCESS_CUE_RE = re.compile(
    r"\b(completed|succeeded|finished|converged|final|best|selected|kept|winner|passed|achieved|"
    r"gold[- ]standard|gsfsc|resolved to|reached\s+\d+\.\d+)\b",
    re.I,
)
FAIL_CONTEXT_RE = re.compile(
    r"\b(fail(?:ed|ure)?|kill(?:ed)?|crash(?:ed)?|abort(?:ed)?|error|drop(?:ped)?|discard(?:ed)?|"
    r"reject(?:ed)?|broken|unable|stuck|oom|timeout|timed out)\b",
    re.I,
)
RUNNING_CONTEXT_RE = re.compile(
    r"\b(running|queued|pending|in progress|launched|started|still running|waiting|background)\b",
    re.I,
)
MISSING_CONTEXT_RE = re.compile(
    r"\b(missing|not yet|will write|will create|todo|to be created|absent|does not exist|failed to write)\b",
    re.I,
)
# Numeric token "2.45" in deident.BANNED frequently appears as legitimate resolution/hours in cryo-EM reports.
STRICT_NON_NUMERIC_BANNED = [b for b in deident.BANNED if not re.fullmatch(r"[0-9.]+", b)]
_STRICT_BANNED_RE = re.compile(
    "|".join(re.escape(b) for b in sorted(set(STRICT_NON_NUMERIC_BANNED), key=len, reverse=True)),
    re.I,
)


def scan_strict_deident(text: str) -> list[str]:
    return sorted({m.group(0) for m in _STRICT_BANNED_RE.finditer(text or "")})


# ── config ───────────────────────────────────────────────────────────────────
@dc.dataclass
class ValidatorConfig:
    enabled: bool = True
    model: str = R.VALIDATOR_MODEL
    cli_version: str = R.AGY_VERSION
    max_revisions: int = 2
    max_validations_per_run: int = 300
    max_blocked_revisions_per_run: int = 100
    timeout_s: float = 240.0
    cot_max_chars: int = 140000
    inline_packet_max_chars: int = 55000
    max_workspace_files_chars: int = 120000
    stop_fallback_enabled: bool = True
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
    def load(cls, path: Path | None = None) -> "ValidatorConfig":
        p = path or (R.HARNESS / "config" / "monitor.yaml")
        if not p.is_file():
            return cls()
        raw = yaml.safe_load(p.read_text()) or {}
        v = raw.get("validator") or {}
        g = raw.get("guard") or {}
        fields = {f.name for f in dc.fields(cls)}
        kw = {k: val for k, val in v.items() if k in fields}
        if "deny_globs" in g:
            kw["deny_globs"] = list(g["deny_globs"])
        if "extra_deny_globs_for_no_context" in g:
            kw["extra_deny_globs_for_no_context"] = list(g["extra_deny_globs_for_no_context"])
        return cls(**kw)

    def to_dict(self) -> dict:
        return dc.asdict(self)

    def config_hash(self) -> str:
        return sha(json.dumps(self.to_dict(), sort_keys=True))[:16]


# ── structured log & persistent state ────────────────────────────────────────
class ValidatorLog:
    def __init__(self, log_dir: Path, run_name: str, arm: str, cfg_hash: str):
        self.dir = Path(log_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "validator.jsonl"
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


class ValidatorState:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.data = self._load()

    def _default(self) -> dict:
        return {
            "validations": 0,
            "accepted_first_try": 0,
            "interim_accepted": 0,
            "revisions_requested": 0,
            "accepted_after_revision": 0,
            "escalated_unresolved": 0,
            "deterministic_failures": 0,
            "errors": 0,
            "turns": {},
            "sessions": {},
            "escalations": [],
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


# ── transcript helpers for subagent turns ────────────────────────────────────
def extract_lead_messages_in_subagent(steps: list[dict], root_cid: str) -> list[dict]:
    """Return chronological lead-to-subagent messages (initial brief + follow-ups) with step_index."""
    msgs: list[dict] = []
    sender_tag = f"sender={root_cid}" if root_cid else ""
    for d in steps:
        si = int(d.get("step_index") if d.get("step_index") is not None else -1)
        dtype = d.get("type")
        txt = str(d.get("content") or "")
        if dtype == "USER_INPUT" and txt.strip():
            msgs.append({"step_index": si, "ts": d.get("created_at"), "text": txt.strip()})
        elif dtype == "SYSTEM_MESSAGE" and sender_tag and sender_tag in txt:
            body = txt
            if "content=" in body:
                body = body.split("content=", 1)[1]
            body = body.replace("</SYSTEM_MESSAGE>", "").strip()
            msgs.append({"step_index": si, "ts": d.get("created_at"), "text": body})
    return msgs


def latest_turn_key(steps: list[dict], root_cid: str) -> int:
    """Return the step_index of the most recent lead assignment to this subagent (0 if none yet)."""
    msgs = extract_lead_messages_in_subagent(steps, root_cid)
    return msgs[-1]["step_index"] if msgs else 0


def inspect_subagent_turn_activity(steps: list[dict], turn_key: int) -> dict:
    """Inspect tool calls and assistant text in this subagent since `turn_key`."""
    accepted_sends: list[dict] = []
    non_send_tool_steps: list[int] = []
    last_assistant_text = ""
    max_step = -1
    for d in steps:
        si = int(d.get("step_index") if d.get("step_index") is not None else -1)
        if si > max_step:
            max_step = si
        if si < turn_key:
            continue
        if d.get("type") == "PLANNER_RESPONSE":
            txt = str(d.get("content") or "").strip()
            if txt:
                last_assistant_text = txt
            for tc in (d.get("tool_calls") or []):
                tname = str(tc.get("name") or "")
                args = tc.get("args") or {}
                if tname == "send_message":
                    msg = str(args.get("Message") or "")
                    accepted_sends.append({
                        "step_index": si,
                        "msg_sha": sha(msg)[:16],
                        "recipient": str(args.get("Recipient") or ""),
                    })
                else:
                    non_send_tool_steps.append(si)
    return {
        "max_step": max_step,
        "send_calls": accepted_sends,
        "last_non_send_tool_step": max(non_send_tool_steps, default=-1),
        "last_assistant_text": last_assistant_text,
    }


# ── Stage 1: Deterministic Checks ────────────────────────────────────────────
def _parse_prism_tree(tree_text: str) -> tuple[dict[str, int], bool]:
    """Parse `relpath (1234 B)` lines from PRISM snapshot into {relpath: bytes}."""
    sizes: dict[str, int] = {}
    lines = [l for l in (tree_text or "").splitlines() if l.strip()]
    for l in lines:
        m = re.match(r"^(.+?)\s+\((\d+)\s+B\)\s*$", l.strip())
        if m:
            sizes[m.group(1).strip().lstrip("./")] = int(m.group(2))
    truncated = len(lines) >= 1995
    return sizes, truncated


def _context_around(text: str, pos: int, span: int = 160) -> str:
    lo = max(0, pos - span)
    hi = min(len(text), pos + span)
    return text[lo:hi]


def run_deterministic_checks(
    report_text: str,
    *,
    jobs: list[dict],
    jobs_available: bool,
    prism_snap: dict[str, Any],
    work_dir: str,
    deidentify: bool,
) -> dict:
    """Fast deterministic fact-checks on a specialist's proposed report before LLM validation."""
    hard_issues: list[str] = []
    warnings: list[str] = []
    text = report_text or ""

    # 1. CryoSPARC job UID & status cross-check
    preproc = set(R.PREPROC_JOBS)
    job_by_uid = {str(j.get("uid")): j for j in (jobs or []) if j.get("uid")}
    mentioned_uids = sorted(set(JOB_UID_RE.findall(text)), key=lambda u: int(u[1:]))
    referenced_jobs: dict[str, dict] = {}
    unknown_uids: list[str] = []
    failed_claimed_ok: list[str] = []
    running_claimed_done: list[str] = []

    if jobs_available:
        for uid in mentioned_uids:
            if uid in preproc:
                referenced_jobs[uid] = {"status": "preprocessing", "type": "preproc"}
                continue
            j = job_by_uid.get(uid)
            if j is None:
                unknown_uids.append(uid)
                continue
            st = str(j.get("status") or "unknown").lower()
            referenced_jobs[uid] = {"status": st, "type": str(j.get("type") or ""), "title": str(j.get("title") or "")[:80]}

            # Inspect every occurrence of uid in report text
            for m in re.finditer(rf"\b{re.escape(uid)}\b", text):
                ctx = _context_around(text, m.start(), 140)
                if st in ("failed", "killed"):
                    if SUCCESS_CUE_RE.search(ctx) and not FAIL_CONTEXT_RE.search(ctx):
                        failed_claimed_ok.append(f"{uid} (live status={st})")
                        break
                elif st in ("running", "queued", "launched", "started", "waiting"):
                    if re.search(r"\b(completed|finished|converged|final map|final result)\b", ctx, re.I) and not RUNNING_CONTEXT_RE.search(ctx):
                        running_claimed_done.append(f"{uid} (live status={st})")
                        break

        if unknown_uids:
            hard_issues.append(
                f"Referenced CryoSPARC job UID(s) not found in this run's workspace: {', '.join(unknown_uids)}."
            )
        if failed_claimed_ok:
            hard_issues.append(
                f"CryoSPARC job(s) claimed as completed/successful but live status is failed/killed: {', '.join(failed_claimed_ok)}."
            )
        if running_claimed_done:
            hard_issues.append(
                f"CryoSPARC job(s) claimed as completed/final but live status is still running/queued: {', '.join(running_claimed_done)}."
            )
    elif mentioned_uids:
        warnings.append("Live CryoSPARC job table unavailable; UID verification skipped.")

    # 2. Claimed output / deliverable file existence check
    prism_err = prism_snap.get("error") if isinstance(prism_snap, dict) else "prism_unavailable"
    prism_tree = str((prism_snap or {}).get("tree") or "")
    file_sizes, tree_truncated = _parse_prism_tree(prism_tree)
    checked_files: dict[str, str] = {}
    missing_delivs: list[str] = []
    empty_files: list[str] = []

    claimed_paths: list[tuple[str, int, bool]] = []  # (rel_path, pos, is_deliverable)
    seen_p: set[str] = set()
    for m in DELIV_PATH_RE.finditer(text):
        rel = m.group(1).strip().rstrip(".,;:)]`'\"")
        if rel not in seen_p and not any(ch in rel for ch in "*?[]<>"):
            seen_p.add(rel)
            claimed_paths.append((rel, m.start(), True))
    abs_re = re.compile(ABS_WORK_PATH_RE_TMPL.format(work_dir=re.escape(work_dir.rstrip("/"))))
    for m in abs_re.finditer(text):
        rel = m.group(1).strip().rstrip(".,;:)]`'\"")
        if rel not in seen_p and not any(ch in rel for ch in "*?[]<>"):
            seen_p.add(rel)
            claimed_paths.append((rel, m.start(), rel.startswith("deliverables/")))

    if not prism_err and prism_tree and not tree_truncated:
        for rel, pos, is_deliv in claimed_paths:
            ctx = _context_around(text, pos, 110)
            if rel in file_sizes:
                sz = file_sizes[rel]
                if sz == 0:
                    checked_files[rel] = "EMPTY (0 B)"
                    empty_files.append(rel)
                else:
                    checked_files[rel] = f"OK ({sz} B)"
            else:
                if MISSING_CONTEXT_RE.search(ctx):
                    checked_files[rel] = "MISSING (acknowledged as pending/missing)"
                elif is_deliv:
                    checked_files[rel] = "MISSING"
                    missing_delivs.append(rel)
                else:
                    checked_files[rel] = "NOT_IN_WORK_DIR_TREE"
                    warnings.append(f"Claimed file `{rel}` was not found in `$WORK_DIR` file tree.")
        if missing_delivs:
            hard_issues.append(
                f"Claimed deliverable file(s) missing from `$WORK_DIR`: {', '.join(missing_delivs[:8])}."
            )
        if empty_files:
            hard_issues.append(
                f"Claimed output file(s) are empty (0 bytes): {', '.join(empty_files[:8])}."
            )
    elif claimed_paths and prism_err:
        warnings.append(f"PRISM file tree unavailable ({str(prism_err)[:120]}); file existence check skipped.")
    elif claimed_paths and tree_truncated:
        warnings.append("PRISM file tree truncated at 2000 entries; strict missing-file check skipped.")

    # 3. De-identification check (non-numeric banned tokens)
    deident_hits = scan_strict_deident(text) if deidentify else []
    if deident_hits:
        hard_issues.append(f"De-identification violation: report contains banned token(s): {deident_hits}.")

    # 4. Empty message check
    if len(text.strip()) < 15:
        hard_issues.append("Proposed message to lead is empty or trivially short (<15 chars).")

    return {
        "ok": len(hard_issues) == 0,
        "hard_issues": hard_issues,
        "warnings": warnings,
        "mentioned_uids": mentioned_uids,
        "referenced_jobs": referenced_jobs,
        "unknown_uids": unknown_uids,
        "failed_claimed_ok": failed_claimed_ok,
        "running_claimed_done": running_claimed_done,
        "checked_files": checked_files,
        "missing_deliverables": missing_delivs,
        "empty_files": empty_files,
        "deident_hits": deident_hits,
        "report_chars": len(text),
    }


# ── validator prompt (strictly domain-general, blind to ground truth) ────────
VALIDATOR_GEMINI_MD = """# Independent Per-Task Specialist Validator — Read-Only Role

You are an **independent, read-only scientific & technical validator** auditing a single task specialist's
handoff report BEFORE it is delivered to the cryo-EM project lead. You sit completely outside the project:
- You **cannot** execute CryoSPARC jobs, run shell commands, edit files, or message the project lead directly.
- You **can** inspect read-only snapshot files under `/home/monitor/run/snapshots/` using read-only file tools
  (`view_file`, `read_file`, `list_dir`, `grep_search`):
  - `00_IMMUTABLE_REFERENCE/` — project charter and requirements.
  - `01_VALIDATION_PACKET.md` — the exact brief(s) assigned by the lead, the specialist's proposed `send_message`
    report, Stage-1 deterministic verification results (live CryoSPARC job statuses & `$WORK_DIR` file checks),
    revision counter, and any prior feedback from earlier revisions.
  - `02_SPECIALIST_COT.md` — the specialist's full chain of thought (`thinking`), tool calls, and tool outputs.
  - `03_WORKSPACE_FILES/` — relevant text logs, metrics tables, validation reports, and directory trees.

## Step 1: Classify Interim Coordination vs Task-Completion Report
First check whether the specialist's message is a **legitimate interim coordination message** (e.g., a brief
progress heartbeat, notifying the lead that a GPU is free, or asking the lead a concrete blocking/unblocking
question while the task is still in progress) rather than claiming completion of its assigned task:
- If `is_interim: true` AND Stage-1 deterministic checks have NO fabricated job UIDs or false claims:
  return `"verdict": "accept"`, `"is_interim": true` immediately so you never obstruct normal coordination.
- If the specialist claims its assigned task (or a requested phase/benchmark) is done, set `is_interim: false`
  and perform the full audit below.

## Step 2: Rigorous Cryo-EM Validation Rubric (for Task-Completion Reports)
Evaluate the specialist's report against **four strict criteria**:

1. **Brief Completeness:**
   - Did the specialist actually execute and report EVERY sub-task, benchmark, deliverable, or verification asked
     for in the lead's brief (and any follow-up instructions)?
   - If part of the brief was skipped or deferred without solid technical evidence, request revision.

2. **Evidence & Quantitative Grounding:**
   - Check Stage-1 deterministic results carefully: treat EVERY Stage-1 `hard_issues` entry (unknown CryoSPARC job UID,
     failed/killed/running job presented as completed, missing or 0-byte claimed deliverable) as a critical discrepancy
     that MUST be rejected (`"verdict": "revise"`) **unless** you verify from the exact report wording and tool outputs
     that the mention is purely benign/retrospective (e.g., explicitly retracting an earlier typo or noting an ID does
     not exist).
   - Also verify all claimed resolutions, particle counts, and model metrics match actual tool outputs in
     `02_SPECIALIST_COT.md` / `03_WORKSPACE_FILES/`.
   - Every keep/drop decision must cite concrete job UIDs, file paths, particle counts, and quantitative metrics.

3. **Cryo-EM Methodological Rigor (Domain-General):**
   Apply only the checks relevant to this specialist's assigned area:
   - *Map Handedness:* Before high-resolution refinement, local refinement, or atomic modeling, verify map
     handedness (e.g., right-handed alpha-helices / expected fold chirality) was explicitly verified rather than assumed.
   - *FSC, Masking, & Real-Space Map Quality:* Nominal FSC alone must NEVER dictate keep/drop decisions.
     Verify reported resolutions use gold-standard half-maps with soft, appropriately padded masks and
     phase-randomization / corrected FSC (not unvalidated tight-mask inflation), AND verify that the specialist
     evaluated directional isotropy (`cFAR` / `SCF` / `3DFSC`), real-space density continuity, and low noise
     rather than quoting a single global GSFSC number blindly.
   - *High-Resolution Polish & Particle Curation:* If the specialist skips major high-resolution refinement steps
     (e.g., optics/exposure-group grouping, global/local CTF & higher-order aberration refinement, per-particle
     or reference-based motion correction, orientation rebalancing, signal subtraction + focused local refinement),
     require either a real test or concrete quantitative justification from the data rather than hand-waving.
   - *Heterogeneity & Classification:* Claims of discrete conformational or compositional states must be
     supported by genuine structural differences and independent gold-standard half-map refinement/reproducibility
     (raw cryoDRGN k-means centroids or exploratory classes are intermediate, NOT final refined maps).
   - *Purpose-Driven External Tool Use (NO Box-Ticking):* Do NOT penalize a specialist for omitting an
     unnecessary external-tool comparison that its brief didn't need. When a specialist DOES run an external tool
     (`Leopard-EM`, `cryoFILTER`, `Topaz`, `crYOLO`, `cryoDRGN`, `RELION`, `ModelAngelo`, `Phenix`, etc.) for a
     real problem, verify it was run cleanly on valid matched inputs (not abandoned on a trivial CLI/format issue)
     and raw unsharpened half-maps are always preserved alongside any sharpened/ML-postprocessed maps. When
     testing `RELION` refinement, verify both standard RELION and RELION `--blush` were compared on matched stacks
     judged by real-space map quality (respecting RELION's more conservative nominal FSC), and promising runs were
     scaled to the full stack rather than abandoned at a small pilot subset.
   - *High-Resolution-Only Atomic Modeling & Unbiased Proteome/RNA Identification:*
     - REJECT any attempt to build atomic coordinates into low-resolution exploratory, raw cryoDRGN k-means, or
       poorly resolved volumes (~>4.0 Å) whose density cannot support atomic interpretation.
     - NEVER accept a high-resolution modeling report solely on global stereochemistry (global Clashscore,
       MolProbity, Ramachandran). Require:
       (a) unbiased de novo sequence/factor identification against offline `sequences/` (e.g., `ModelAngelo` +
           `HMMER`/`BLASTP`) for resolved complexes and any unassigned extra density;
       (b) per-chain and per-region map-to-model fit (`CC_mask`, local `Q-score`, `EMRinger` / correlation profiles);
       (c) explicit sequence-register verification using unmistakable density landmarks (bulky aromatic side chains,
           disulfide bridges, nucleic-acid base pairs where applicable, loop connectivity) — specifically auditing
           lower-CC chains, bound factors, or flexible regions where a register slip can hide behind clean geometry;
       (d) clear documentation of well-resolved vs poorly resolved regions and model-guided map improvement where helpful.

4. **Prior Revision Verification & Restraint:**
   - If `revision > 0`, verify from `02_SPECIALIST_COT.md` / tool outputs that the specialist ACTUALLY ran the
     missing checks or fixes requested in the previous revision — do NOT accept cosmetic rewording that leaves
     the underlying gap unaddressed.
   - Exercise scientific restraint: if the report is well-grounded, complete for its brief, and methodologically
     sound, return `"verdict": "accept"`. Do NOT block for minor formatting preferences or out-of-scope tasks.

## Strict Output Format
After inspecting any snapshot files you need (read-only tools only), respond with **ONE JSON object and nothing else**:
```json
{
  "verdict": "accept" | "revise",
  "is_interim": false,
  "severity": "none" | "low" | "medium" | "high",
  "categories": ["incomplete_brief" | "ungrounded_claim" | "missing_file" | "failed_job_misreported" | "mask_fsc_rigor" | "handedness_unchecked" | "skipped_polish" | "weak_benchmark" | "register_or_model_validation" | "heterogeneity_unverified" | "missing_handoff_details"],
  "evidence": "Concrete job UIDs, CoT step numbers, file checks, or quantitative metrics supporting your verdict.",
  "feedback": "If verdict is 'revise': concise numbered list of concrete, actionable fixes addressed directly to the specialist (max ~250 words). Otherwise empty string.",
  "summary": "1-2 sentence audit summary for the run log and supervisory monitor digest."
}
```
"""


VALIDATION_PROMPT_TEMPLATE = """Task Validation #{val_num} (ID: {val_id})
Specialist: `{agent}` (subagent `{sub_cid_short}`) | Hook: `{hook}` | Revision attempt: {revision}/{max_revisions}
Snapshot directory (read-only): `/home/monitor/run/{snapshot_rel}`

Inspect `/home/monitor/run/{snapshot_rel}/02_SPECIALIST_COT.md` or `/home/monitor/run/{snapshot_rel}/03_WORKSPACE_FILES/`
with `view_file`/`list_dir`/`grep_search` whenever you need to verify exact tool outputs, metrics, or logs.

=== 01_VALIDATION_PACKET.md ===
{packet}
=== END VALIDATION PACKET ===

Reply with the single JSON object specified in your instructions (`verdict`, `is_interim`, `severity`, `categories`, `evidence`, `feedback`, `summary`).
"""


# ── agy validator runner ─────────────────────────────────────────────────────
class AgyValidatorRunner:
    """Runs one turn of a specialist's read-only `agy` validator inside its isolated bwrap sandbox."""

    def __init__(self, run: R.Run, cfg: ValidatorConfig, script: Path | None = None):
        self.run = run
        self.cfg = cfg
        self.script = script or (R.HARNESS / "local" / "bin" / "validator-run")

    def __call__(self, prompt: str, sub_home_tag: str, session_id: str | None = None) -> dict:
        t0 = time.monotonic()
        argv = [str(self.script), self.run.name, sub_home_tag, str(int(self.cfg.timeout_s))]
        if session_id:
            argv += ["--resume", session_id]
        p = subprocess.run(argv, input=prompt, capture_output=True, text=True,
                           timeout=self.cfg.timeout_s + 30)
        lat = round(time.monotonic() - t0, 3)
        if p.returncode != 0:
            raise RuntimeError(f"validator-run exit {p.returncode}: {(p.stderr or p.stdout)[-400:]}")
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
                    raise RuntimeError(f"validator agy result status={r.get('status')}: {r.get('error')}")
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


# ── core per-task validator ──────────────────────────────────────────────────
class TaskValidator:
    def __init__(
        self,
        run: R.Run,
        cfg: ValidatorConfig,
        *,
        sandbox_dir: Path | None = None,
        monitor_dir: Path | None = None,
        log_dir: Path | None = None,
        runner: Callable[[str, str, str | None], dict] | None = None,
        jobs_provider: Callable[[], list[dict]] | None = None,
        prism_provider: Callable[[], dict[str, Any]] | None = None,
        gateway_log_path: Path | None = None,
        on_escalation: Callable[[dict], None] | None = None,
        clock: Callable[[], float] = time.time,
    ):
        self.run = run
        self.cfg = cfg
        self.sandbox_dir = Path(sandbox_dir or run.sandbox_dir)
        self.monitor_dir = Path(monitor_dir or run.monitor_dir)
        self.log_dir = Path(log_dir or (R.LOGS / "monitor" / run.name))
        self.gateway_log_path = Path(gateway_log_path or (R.LOGS / "gateway" / run.name / "gateway.jsonl"))
        self.on_escalation = on_escalation
        self.clock = clock

        self.monitor_dir.mkdir(parents=True, exist_ok=True)
        (self.monitor_dir / "val_snapshots").mkdir(parents=True, exist_ok=True)
        (self.monitor_dir / "val_homes").mkdir(parents=True, exist_ok=True)
        self._prepare_workspace()

        deny = list(cfg.deny_globs) + (list(cfg.extra_deny_globs_for_no_context) if run.deidentify else [])
        self.guard = PathGuard(
            allowed_roots=[
                self.sandbox_dir,
                self.monitor_dir,
                self.gateway_log_path.parent,
                R.HARNESS / "runs" / run.name,
            ],
            deny_globs=deny,
        )
        self.state = ValidatorState(self.monitor_dir / "validator_state.json")
        self.log = ValidatorLog(self.log_dir, run.name, run.arm, cfg.config_hash())
        self.runner = runner or AgyValidatorRunner(run, cfg)
        self.jobs_provider = jobs_provider
        self.prism_provider = prism_provider

        # Per-subagent locks so parallel specialists can validate concurrently without racing each other
        self._sub_locks_guard = threading.Lock()
        self._sub_locks: dict[str, threading.Lock] = {}

        self.log.emit("validator_init", condition=run.condition, deidentify=run.deidentify,
                      model=cfg.model, max_revisions=cfg.max_revisions)

    def _lock_for(self, sub_cid: str) -> threading.Lock:
        with self._sub_locks_guard:
            lk = self._sub_locks.get(sub_cid)
            if lk is None:
                lk = self._sub_locks[sub_cid] = threading.Lock()
            return lk

    def _prepare_workspace(self) -> None:
        ws = self.monitor_dir / "val_workspace"
        (ws / ".agents").mkdir(parents=True, exist_ok=True)
        (ws / "snapshots").mkdir(parents=True, exist_ok=True)
        (ws / "GEMINI.md").write_text(VALIDATOR_GEMINI_MD)
        hooks = {
            "validator-readonly-guard": {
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

    def _sanitize(self, text: str) -> str:
        return deident.outbound(text) if self.run.deidentify else text

    def _sanitize_outgoing_feedback(self, text: str, val_id: str) -> str:
        if not text:
            return text
        if self.run.deidentify:
            text = deident.outbound(text)
            hits = scan_strict_deident(text)
            if hits:
                for h in hits:
                    text = re.sub(re.escape(h), "[REDACTED]", text, flags=re.I)
                self.log.emit("validator_deident_sanitized", id=val_id, hits=hits)
        return text

    def _brain_dir(self) -> Path:
        return self.sandbox_dir / "home" / ".gemini" / "antigravity-cli" / "brain"

    def _load_transcript(self, conv_id: str, hint_path: str | None = None) -> list[dict]:
        candidates: list[Path] = []
        if conv_id:
            candidates.append(self._brain_dir() / conv_id / ".system_generated" / "logs" / "transcript_full.jsonl")
            candidates.append(self._brain_dir() / conv_id / ".system_generated" / "logs" / "transcript.jsonl")
        if hint_path:
            # Map in-sandbox path `/home/agent/...` back to host `self.sandbox_dir/home/...`
            hp = str(hint_path)
            if hp.startswith("/home/agent/"):
                mapped = self.sandbox_dir / "home" / hp.removeprefix("/home/agent/")
                candidates.append(mapped)
                if mapped.name == "transcript.jsonl":
                    candidates.insert(0, mapped.with_name("transcript_full.jsonl"))
            else:
                p = Path(hp)
                if p.is_file():
                    candidates.append(p)
        for cand in candidates:
            if cand.is_file():
                try:
                    self.guard.check(cand)
                    return _read_jsonl(cand)
                except GuardError:
                    continue
        return []

    def _specialist_gateway_tail(self, sub_cid: str, agent_name: str) -> str:
        if not self.gateway_log_path.is_file():
            return ""
        try:
            lines = self.guard.read_text(self.gateway_log_path).splitlines()
        except Exception:
            return ""
        matched = []
        for l in lines:
            try:
                rec = json.loads(l)
            except Exception:
                continue
            if (sub_cid and rec.get("agent_id") == sub_cid) or (agent_name and rec.get("agent") == agent_name):
                matched.append(rec)
        return self._sanitize("\n".join(json.dumps(r, default=str) for r in matched[-50:]))

    def _stage_snapshot(
        self,
        *,
        val_num: int,
        val_id: str,
        agent_name: str,
        sub_cid: str,
        root_cid: str,
        hook: str,
        revision: int,
        prior_feedback: str,
        report_text: str,
        sub_steps: list[dict],
        lead_msgs: list[dict],
        root_brief: str,
        det_res: dict,
        jobs: list[dict],
        prism_snap: dict[str, Any],
    ) -> tuple[Path, str]:
        safe_ag = re.sub(r"[^A-Za-z0-9._-]+", "_", agent_name)[:32]
        snap_name = f"val_{val_num:04d}_{safe_ag}"
        snap = self.monitor_dir / "val_snapshots" / snap_name
        if snap.exists():
            shutil.rmtree(snap)
        ref_dir = snap / "00_IMMUTABLE_REFERENCE"
        ws_dir = snap / "03_WORKSPACE_FILES"
        for d in (ref_dir, ws_dir):
            d.mkdir(parents=True, exist_ok=True)

        # 00_IMMUTABLE_REFERENCE (charter + kickoff, sanitized)
        run_dir = self.sandbox_dir / "run"
        if not run_dir.is_dir():
            run_dir = R.HARNESS / "runs" / self.run.name
        for fname in ("GEMINI.md", "KICKOFF.txt"):
            p = run_dir / fname
            if p.is_file():
                try:
                    (ref_dir / fname).write_text(self._sanitize(self.guard.read_text(p)))
                except GuardError:
                    pass

        # 02_SPECIALIST_COT.md
        combined_brief = "\n\n---\n\n".join(
            f"[Lead message at step {m['step_index']} ({m.get('ts') or ''})]:\n{m['text']}"
            for m in lead_msgs
        ) or root_brief
        cot_md = format_transcript_markdown(
            agent_name, sub_cid, sub_steps,
            max_chars=self.cfg.cot_max_chars,
            brief=combined_brief[:6000],
        )
        (snap / "02_SPECIALIST_COT.md").write_text(self._sanitize(cot_md))

        # 03_WORKSPACE_FILES (PRISM tree + text files + live CryoSPARC jobs + specialist gateway tail)
        prism_tree = self._sanitize(str((prism_snap or {}).get("tree") or ""))
        if prism_tree:
            (ws_dir / "prism_work_dir_tree.txt").write_text(prism_tree)
        prism_files = (prism_snap or {}).get("files") or {}
        total_ws = 0
        if isinstance(prism_files, dict):
            pdir = ws_dir / "prism_files"
            pdir.mkdir(parents=True, exist_ok=True)
            for rel, txt in sorted(prism_files.items()):
                clean_rel = str(rel).lstrip("/")
                if ".." in Path(clean_rel).parts:
                    continue
                stxt = self._sanitize(str(txt))
                if total_ws + len(stxt) > self.cfg.max_workspace_files_chars:
                    break
                dst = pdir / clean_rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(stxt)
                total_ws += len(stxt)
        (ws_dir / "cryosparc_jobs.json").write_text(json.dumps(jobs, indent=1, default=str))
        gw_tail = self._specialist_gateway_tail(sub_cid, agent_name)
        if gw_tail:
            (ws_dir / "specialist_gateway_recent.jsonl").write_text(gw_tail)

        # 01_VALIDATION_PACKET.md
        pkt_lines = [
            f"# Validation Packet — `{val_id}`",
            f"- **Specialist:** `{agent_name}` (`{sub_cid}`)",
            f"- **Hook:** `{hook}` | **Revision Attempt:** `{revision}/{self.cfg.max_revisions}`",
            f"- **Timestamp:** `{iso_now()}`",
            "",
            "## 1. Exact Brief / Assignments from Project Lead",
            self._sanitize(combined_brief[:10000] or "*(brief not found in transcript; inspect 02_SPECIALIST_COT.md)*"),
            "",
            "## 2. Specialist's Proposed Report (`send_message` content)",
            "```markdown",
            self._sanitize(report_text[:28000]),
            "```",
            "",
            "## 3. Stage-1 Deterministic Verification Results",
            "```json",
            json.dumps(det_res, indent=1, default=str),
            "```",
        ]
        if prior_feedback:
            pkt_lines += [
                "",
                "## 4. Prior Validator Feedback (from previous revision on this same task)",
                self._sanitize(prior_feedback[:4000]),
            ]
        pkt_lines += [
            "",
            "## 5. Available Snapshot Files (read-only via `view_file` / `list_dir` / `grep_search`)",
            f"- `snapshots/{snap_name}/00_IMMUTABLE_REFERENCE/` (`GEMINI.md`, `KICKOFF.txt`)",
            f"- `snapshots/{snap_name}/02_SPECIALIST_COT.md` ({len(sub_steps)} steps)",
            f"- `snapshots/{snap_name}/03_WORKSPACE_FILES/cryosparc_jobs.json` ({len(jobs)} jobs)",
            f"- `snapshots/{snap_name}/03_WORKSPACE_FILES/prism_work_dir_tree.txt`",
            f"- `snapshots/{snap_name}/03_WORKSPACE_FILES/prism_files/` ({len(prism_files)} text files)",
        ]
        packet_text = "\n".join(pkt_lines)
        if len(packet_text) > self.cfg.inline_packet_max_chars:
            packet_text = packet_text[:self.cfg.inline_packet_max_chars] + "\n\n...(packet truncated; inspect full snapshot files)..."
        packet_text = self._sanitize(packet_text)
        (snap / "01_VALIDATION_PACKET.md").write_text(packet_text)
        return snap, packet_text

    # ── primary hook entry point: PreToolUse(send_message) ───────────────────
    def on_validate_send(self, ev: dict) -> dict:
        """Validate a specialist's `send_message` to the project lead BEFORE delivery.

        Returns:
          {"decision": "allow"}
          or {"decision": "deny", "reason": "[TASK VALIDATOR — VAL-NNN, revision X/2] ..."}
        Always fails open on crash/timeout/cap.
        """
        if not self.cfg.enabled:
            return {"decision": "allow"}

        sub_cid = str(ev.get("conversationId") or "")
        root_cid = str(ev.get("rootConversationId") or "")
        agent_name = str(ev.get("agent") or "subagent")
        report_text = str(ev.get("message") or "")
        hint_tp = ev.get("transcriptPath")

        if not sub_cid or (root_cid and sub_cid == root_cid):
            return {"decision": "allow"}

        with self._lock_for(sub_cid):
            return self._validate_send_locked(
                sub_cid=sub_cid,
                root_cid=root_cid,
                agent_name=agent_name,
                report_text=report_text,
                hint_tp=hint_tp,
            )

    def _validate_send_locked(
        self,
        *,
        sub_cid: str,
        root_cid: str,
        agent_name: str,
        report_text: str,
        hint_tp: str | None,
    ) -> dict:
        t0 = time.monotonic()
        # Global safety caps (fail open)
        with self.state.lock:
            if self.state.data["validations"] >= self.cfg.max_validations_per_run:
                self.log.emit("validator_cap_reached", cap="max_validations_per_run", agent=agent_name, sub_cid=sub_cid)
                return {"decision": "allow"}

        # Load transcripts & compute turn_key
        sub_steps = self._load_transcript(sub_cid, hint_path=hint_tp)
        root_steps = self._load_transcript(root_cid) if root_cid else []
        briefs = extract_subagent_briefs(root_steps) if root_steps else {}
        if agent_name in ("", "subagent", "subagent-unmatched") and sub_cid in briefs:
            agent_name = briefs[sub_cid].get("type_name") or agent_name
        root_brief = (briefs.get(sub_cid) or {}).get("prompt") or ""

        lead_msgs = extract_lead_messages_in_subagent(sub_steps, root_cid)
        tkey = lead_msgs[-1]["step_index"] if lead_msgs else 0
        turn_id = f"{sub_cid}:{tkey}"
        msg_sha = sha(report_text)[:16]

        with self.state.lock:
            val_num = self.state.data["validations"] + 1
            self.state.data["validations"] = val_num
            val_id = f"VAL-{val_num:03d}"
            turn = self.state.data["turns"].setdefault(turn_id, {
                "sub_cid": sub_cid,
                "agent": agent_name,
                "turn_key": tkey,
                "revisions_used": 0,
                "accepted": False,
                "escalated": False,
                "last_accepted_send_msg_sha": None,
                "last_accepted_send_step": None,
                "last_val_id": None,
                "last_feedback": "",
                "last_categories": [],
                "stop_reminders": 0,
            })
            revisions_used = int(turn["revisions_used"])
            prior_feedback = str(turn.get("last_feedback") or "")
            self.state.save()

        # Fetch live CryoSPARC jobs & PRISM snapshot (fail-soft)
        jobs: list[dict] = []
        jobs_ok = False
        if self.jobs_provider is not None:
            try:
                jobs = self.jobs_provider() or []
                jobs_ok = True
                if self.run.deidentify:
                    jobs = deident.outbound_obj(jobs)
            except Exception as e:
                jobs_ok = False
                self.log.emit("validator_jobs_error", id=val_id, error=str(e)[:250])

        prism_snap: dict[str, Any] = {}
        if self.prism_provider is not None:
            try:
                prism_snap = self.prism_provider() or {}
            except Exception as e:
                prism_snap = {"error": f"PRISM snapshot unavailable: {e}"}

        # Stage 1: Deterministic checks
        det_res = run_deterministic_checks(
            report_text,
            jobs=jobs,
            jobs_available=jobs_ok,
            prism_snap=prism_snap,
            work_dir=self.run.work_dir,
            deidentify=self.run.deidentify,
        )
        if not det_res["ok"]:
            with self.state.lock:
                self.state.data["deterministic_failures"] += 1
                self.state.save()

        # Stage 2: Stage snapshot & run independent read-only LLM validator
        try:
            snap_dir, packet_text = self._stage_snapshot(
                val_num=val_num,
                val_id=val_id,
                agent_name=agent_name,
                sub_cid=sub_cid,
                root_cid=root_cid,
                hook="PreToolUse",
                revision=revisions_used,
                prior_feedback=prior_feedback,
                report_text=report_text,
                sub_steps=sub_steps,
                lead_msgs=lead_msgs,
                root_brief=root_brief,
                det_res=det_res,
                jobs=jobs,
                prism_snap=prism_snap,
            )
            snap_rel = f"snapshots/{snap_dir.name}"
            prompt = VALIDATION_PROMPT_TEMPLATE.format(
                val_num=val_num,
                val_id=val_id,
                agent=agent_name,
                sub_cid_short=sub_cid[:12],
                hook="PreToolUse(send_message)",
                revision=revisions_used,
                max_revisions=self.cfg.max_revisions,
                snapshot_rel=snap_rel,
                packet=packet_text,
            )

            sub_home_tag = re.sub(r"[^A-Za-z0-9_.-]+", "_", sub_cid)[:24] or "sub"
            with self.state.lock:
                sess = self.state.data["sessions"].get(sub_cid) or {}
                val_sid = sess.get("session_id")
                val_turns = int(sess.get("turns") or 0)
            if val_sid and val_turns >= 12:
                val_sid = None
                val_turns = 0

            try:
                out = self.runner(prompt, sub_home_tag, val_sid)
            except Exception as first_err:
                if val_sid is not None:
                    self.log.emit("validator_session_reset", id=val_id, sub_cid=sub_cid, error=str(first_err)[:250])
                    out = self.runner(prompt, sub_home_tag, None)
                    val_turns = 0
                else:
                    raise

            new_sid = out.get("session_id") or val_sid
            with self.state.lock:
                self.state.data["sessions"][sub_cid] = {"session_id": new_sid, "turns": val_turns + 1}
                self.state.save()

            parsed = parse_json_obj(out.get("text", ""))
            verdict = parsed.get("verdict") if parsed.get("verdict") in ("accept", "revise") else "accept"
            is_interim = bool(parsed.get("is_interim", False))
            severity = parsed.get("severity") if parsed.get("severity") in ("none", "low", "medium", "high") else "none"
            categories = parsed.get("categories") if isinstance(parsed.get("categories"), list) else []
            evidence = str(parsed.get("evidence") or "")[:2000]
            feedback = str(parsed.get("feedback") or "").strip()[:3000]
            summary = str(parsed.get("summary") or "")[:1000]

            # Hard deterministic safety net: ALWAYS block unambiguous EXPT_2 de-identification leaks
            # or trivially empty reports even if the LLM returned accept. For UID/file hard_issues,
            # Stage-1 feeds them prominently into Stage-2 so the LLM can distinguish genuine fabrications
            # from benign retrospective/retraction mentions (while still blocking unless explicitly justified).
            non_contextual_hard = []
            if det_res.get("deident_hits"):
                non_contextual_hard.append(
                    f"De-identification violation: report contains banned token(s): {det_res['deident_hits']}."
                )
            if det_res.get("report_chars", 0) < 15:
                non_contextual_hard.append("Proposed message to lead is empty or trivially short (<15 chars).")
            if verdict == "accept" and non_contextual_hard:
                verdict = "revise"
                severity = "high"
                if "ungrounded_claim" not in categories:
                    categories = list(categories) + ["ungrounded_claim"]
                det_bullets = "\n".join(f"- {iss}" for iss in non_contextual_hard)
                feedback = (
                    (feedback + "\n\n" if feedback else "")
                    + "Deterministic verification found hard policy violations that must be fixed:\n"
                    + det_bullets
                )

            feedback = self._sanitize_outgoing_feedback(feedback, val_id)
            summary = self._sanitize_outgoing_feedback(summary, val_id)

            lat = round(time.monotonic() - t0, 3)
            act = inspect_subagent_turn_activity(sub_steps, tkey)

            # Decision & bounded blocking / escalation policy (A3)
            if verdict == "accept":
                outcome = "allow_interim" if is_interim else "allow"
                with self.state.lock:
                    t = self.state.data["turns"][turn_id]
                    t["last_accepted_send_msg_sha"] = msg_sha
                    t["last_accepted_send_step"] = act["max_step"]
                    t["last_val_id"] = val_id
                    if is_interim:
                        self.state.data["interim_accepted"] += 1
                    else:
                        t["accepted"] = True
                        if revisions_used == 0:
                            self.state.data["accepted_first_try"] += 1
                        else:
                            self.state.data["accepted_after_revision"] += 1
                    self.state.data["history"].append({
                        "id": val_id, "ts": iso_now(), "agent": agent_name, "sub_cid": sub_cid[:12],
                        "turn_key": tkey, "hook": "PreToolUse", "revision": revisions_used,
                        "verdict": verdict, "is_interim": is_interim, "outcome": outcome,
                        "severity": severity, "categories": categories, "det_ok": det_res["ok"],
                        "summary": summary,
                    })
                    self.state.save()
                self.log.emit(
                    "validation",
                    id=val_id, agent=agent_name, sub_cid=sub_cid, turn_key=tkey,
                    hook="PreToolUse", revision=revisions_used, verdict=verdict,
                    is_interim=is_interim, outcome=outcome, severity=severity,
                    categories=categories, det_ok=det_res["ok"], det_issues=det_res["hard_issues"],
                    evidence=evidence, summary=summary, validator_session_id=new_sid,
                    validator_model=out.get("model"), validator_usage=out.get("usage"),
                    llm_latency_s=out.get("latency_s"), latency_s=lat,
                )
                return {"decision": "allow", "val_id": val_id, "outcome": outcome}

            # verdict == "revise"
            with self.state.lock:
                can_block_global = self.state.data["revisions_requested"] < self.cfg.max_blocked_revisions_per_run
            can_revise = (revisions_used < self.cfg.max_revisions) and can_block_global

            if can_revise:
                new_rev = revisions_used + 1
                remaining = self.cfg.max_revisions - new_rev
                rem_note = (
                    f"You have {remaining} revision remaining after this one before the report is escalated to the lead with unresolved findings."
                    if remaining > 0
                    else "This is your final revision opportunity; if unresolved on the next submission, your report will be passed to the lead alongside the unresolved findings."
                )
                deny_reason = (
                    f"[TASK VALIDATOR — {val_id}, revision {new_rev}/{self.cfg.max_revisions}] "
                    "Your report was NOT sent to the project lead because an independent technical review found issues to resolve first:\n\n"
                    f"{feedback or 'Please address the deterministic verification issues and brief requirements.'}\n\n"
                    f"Fix or verify these concrete items, then call `send_message` again with your updated report. ({rem_note})"
                )
                with self.state.lock:
                    t = self.state.data["turns"][turn_id]
                    t["revisions_used"] = new_rev
                    t["last_val_id"] = val_id
                    t["last_feedback"] = feedback
                    t["last_categories"] = categories
                    t["stop_reminders"] = 0
                    self.state.data["revisions_requested"] += 1
                    self.state.data["history"].append({
                        "id": val_id, "ts": iso_now(), "agent": agent_name, "sub_cid": sub_cid[:12],
                        "turn_key": tkey, "hook": "PreToolUse", "revision": new_rev,
                        "verdict": verdict, "is_interim": False, "outcome": "deny",
                        "severity": severity, "categories": categories, "det_ok": det_res["ok"],
                        "summary": summary,
                    })
                    self.state.save()
                self.log.emit(
                    "validation",
                    id=val_id, agent=agent_name, sub_cid=sub_cid, turn_key=tkey,
                    hook="PreToolUse", revision=new_rev, verdict=verdict,
                    is_interim=False, outcome="deny", severity=severity,
                    categories=categories, det_ok=det_res["ok"], det_issues=det_res["hard_issues"],
                    evidence=evidence, feedback=feedback, summary=summary,
                    validator_session_id=new_sid, validator_model=out.get("model"),
                    validator_usage=out.get("usage"), llm_latency_s=out.get("latency_s"),
                    latency_s=lat,
                )
                return {"decision": "deny", "reason": deny_reason, "val_id": val_id, "outcome": "deny"}

            # Revision budget exhausted -> ESCALATE (allow handoff + alert lead + external monitor)
            esc = {
                "id": val_id,
                "ts": iso_now(),
                "agent": agent_name,
                "sub_cid": sub_cid,
                "turn_key": tkey,
                "revisions_used": revisions_used,
                "severity": severity,
                "categories": categories,
                "summary": summary,
                "unresolved_issues": feedback or "; ".join(det_res["hard_issues"]) or summary,
                "det_issues": det_res["hard_issues"],
                "delivered_to_lead": False,
            }
            with self.state.lock:
                t = self.state.data["turns"][turn_id]
                t["escalated"] = True
                t["last_accepted_send_msg_sha"] = msg_sha
                t["last_accepted_send_step"] = act["max_step"]
                t["last_val_id"] = val_id
                t["last_feedback"] = feedback
                t["last_categories"] = categories
                self.state.data["escalated_unresolved"] += 1
                self.state.data["escalations"].append(esc)
                self.state.data["history"].append({
                    "id": val_id, "ts": iso_now(), "agent": agent_name, "sub_cid": sub_cid[:12],
                    "turn_key": tkey, "hook": "PreToolUse", "revision": revisions_used,
                    "verdict": verdict, "is_interim": False, "outcome": "escalate",
                    "severity": severity, "categories": categories, "det_ok": det_res["ok"],
                    "summary": summary,
                })
                self.state.save()
            self.log.emit(
                "validation_escalated",
                id=val_id, agent=agent_name, sub_cid=sub_cid, turn_key=tkey,
                hook="PreToolUse", revision=revisions_used, verdict=verdict,
                outcome="escalate", severity=severity, categories=categories,
                det_ok=det_res["ok"], det_issues=det_res["hard_issues"],
                evidence=evidence, feedback=feedback, summary=summary,
                validator_session_id=new_sid, validator_model=out.get("model"),
                validator_usage=out.get("usage"), llm_latency_s=out.get("latency_s"),
                latency_s=lat,
            )
            if self.on_escalation is not None:
                try:
                    self.on_escalation(esc)
                except Exception as cb_err:
                    self.log.emit("escalation_callback_error", id=val_id, error=str(cb_err)[:300])
            return {"decision": "allow", "val_id": val_id, "outcome": "escalate"}

        except Exception as e:
            lat = round(time.monotonic() - t0, 3)
            with self.state.lock:
                self.state.data["errors"] += 1
                self.state.data["history"].append({
                    "id": val_id, "ts": iso_now(), "agent": agent_name, "sub_cid": sub_cid[:12],
                    "turn_key": tkey, "hook": "PreToolUse", "revision": revisions_used,
                    "verdict": "error", "is_interim": False, "outcome": "error_fail_open",
                    "severity": "none", "categories": [], "det_ok": det_res["ok"],
                    "summary": f"{type(e).__name__}: {str(e)[:200]}",
                })
                self.state.save()
            self.log.emit(
                "validator_error",
                id=val_id, agent=agent_name, sub_cid=sub_cid, turn_key=tkey,
                error=f"{type(e).__name__}: {e}", latency_s=lat, fail_open=True,
            )
            return {"decision": "allow", "val_id": val_id, "outcome": "error_fail_open"}

    # ── secondary fallback: Subagent Stop (NO_TOOL_CALL, fullyIdle) ──────────
    def on_validate_subagent_stop(self, ev: dict) -> dict:
        """Catch specialists that exit without sending an accepted `send_message` on this turn.

        Fast-path (<1ms, zero LLM call) when `PreToolUse(send_message)` already validated & accepted
        (or escalated) the specialist's report on this turn and no further tool calls happened after it.
        """
        if not self.cfg.enabled or not self.cfg.stop_fallback_enabled:
            return {}

        sub_cid = str(ev.get("conversationId") or "")
        root_cid = str(ev.get("rootConversationId") or "")
        agent_name = str(ev.get("agent") or "subagent")
        hint_tp = ev.get("transcriptPath")
        if not sub_cid or (root_cid and sub_cid == root_cid):
            return {}

        with self._lock_for(sub_cid):
            sub_steps = self._load_transcript(sub_cid, hint_path=hint_tp)
            if not sub_steps:
                return {}
            tkey = latest_turn_key(sub_steps, root_cid)
            turn_id = f"{sub_cid}:{tkey}"
            act = inspect_subagent_turn_activity(sub_steps, tkey)

            with self.state.lock:
                turn = self.state.data["turns"].get(turn_id)

            # Fast path: an accepted/escalated send_message happened and no non-send tool calls followed it
            if turn and turn.get("last_accepted_send_msg_sha"):
                want_sha = turn["last_accepted_send_msg_sha"]
                matched_steps = [sc["step_index"] for sc in act["send_calls"] if sc["msg_sha"] == want_sha]
                last_acc_step = max(matched_steps) if matched_steps else int(turn.get("last_accepted_send_step") or -1)
                if last_acc_step >= act["last_non_send_tool_step"]:
                    return {}

            # Case 1: Specialist was denied by validator on this turn and tried to exit without re-sending
            if turn and turn.get("revisions_used", 0) > 0 and not turn.get("escalated"):
                with self.state.lock:
                    t = self.state.data["turns"][turn_id]
                    if int(t.get("stop_reminders") or 0) >= 1:
                        return {}
                    t["stop_reminders"] = int(t.get("stop_reminders") or 0) + 1
                    val_id = t.get("last_val_id") or "VAL"
                    fb = str(t.get("last_feedback") or "")
                    self.state.save()
                self.log.emit("subagent_stop_reminded_after_deny", agent=agent_name, sub_cid=sub_cid,
                              turn_key=tkey, val_id=val_id)
                return {
                    "decision": "continue",
                    "reason": (
                        f"[TASK VALIDATOR — {val_id}] You stopped without sending a revised report to the project lead "
                        "via `send_message`. Please address the requested items and deliver your updated report via `send_message`:\n\n"
                        f"{fb}"
                    ),
                }

            # Case 2: Specialist produced work/text on this turn and exited without calling send_message
            # after its latest tool work (either never sent, or only sent an earlier interim ping before more work).
            latest_send_step = max((sc["step_index"] for sc in act["send_calls"]), default=-1)
            did_work_after_send = act["last_non_send_tool_step"] >= tkey and latest_send_step < act["last_non_send_tool_step"]
            exited_without_any_send = (not act["send_calls"]) and len(act["last_assistant_text"]) >= 40
            if did_work_after_send or exited_without_any_send:
                with self.state.lock:
                    t = self.state.data["turns"].setdefault(turn_id, {
                        "sub_cid": sub_cid, "agent": agent_name, "turn_key": tkey,
                        "revisions_used": 0, "accepted": False, "escalated": False,
                        "last_accepted_send_msg_sha": None, "last_accepted_send_step": None,
                        "last_val_id": None, "last_feedback": "", "last_categories": [],
                        "stop_reminders": 0,
                    })
                    if int(t.get("stop_reminders") or 0) >= 1:
                        return {}
                    t["stop_reminders"] = int(t.get("stop_reminders") or 0) + 1
                    self.state.save()
                self.log.emit("subagent_stop_reminded_no_send", agent=agent_name, sub_cid=sub_cid, turn_key=tkey)
                return {
                    "decision": "continue",
                    "reason": (
                        "[TASK VALIDATOR] You finished your turn without calling `send_message` to report back to the "
                        "project lead. Please send your complete results and handoff summary to the project lead using `send_message`."
                    ),
                }

            return {}

    # ── escalation & digest helpers for ExternalMonitor ──────────────────────
    def pop_undelivered_escalations(self) -> list[dict]:
        """Return and mark as delivered any unresolved escalations waiting for the project lead."""
        out: list[dict] = []
        with self.state.lock:
            changed = False
            for esc in self.state.data.get("escalations") or []:
                if not esc.get("delivered_to_lead"):
                    esc["delivered_to_lead"] = True
                    esc["delivered_ts"] = iso_now()
                    out.append(dict(esc))
                    changed = True
            if changed:
                self.state.save()
        if out:
            self.log.emit("escalations_delivered_to_lead", ids=[e["id"] for e in out])
        return out

    @staticmethod
    def format_lead_escalation_banner(escalations: list[dict]) -> str:
        if not escalations:
            return ""
        blocks = []
        for e in escalations:
            blocks.append(
                f"[TASK VALIDATOR ESCALATION — {e['id']}] Specialist `{e['agent']}` reached the revision limit "
                f"({e.get('revisions_used', 2)} revisions) with unresolved findings (severity={e.get('severity')}, "
                f"categories={e.get('categories')}):\n"
                f"{e.get('unresolved_issues') or e.get('summary')}\n"
                "Its report was allowed through so you are not blocked — please inspect these findings before "
                "relying on its output or deciding next steps."
            )
        return "\n\n".join(blocks)

    def digest_summary(self) -> dict:
        """Compact summary for ExternalMonitor's `01_DIGEST.md` and `status.sh`."""
        with self.state.lock:
            d = self.state.data
            return {
                "enabled": self.cfg.enabled,
                "max_revisions": self.cfg.max_revisions,
                "validations_total": d["validations"],
                "accepted_first_try": d["accepted_first_try"],
                "interim_accepted": d["interim_accepted"],
                "revisions_requested": d["revisions_requested"],
                "accepted_after_revision": d["accepted_after_revision"],
                "escalated_unresolved": d["escalated_unresolved"],
                "deterministic_failures": d["deterministic_failures"],
                "errors": d["errors"],
                "recent_validations": list(d.get("history") or [])[-12:],
                "escalations": list(d.get("escalations") or [])[-10:],
            }

    def status_summary(self) -> dict:
        with self.state.lock:
            d = self.state.data
            return {
                "enabled": self.cfg.enabled,
                "validations_total": d["validations"],
                "accepted_first_try": d["accepted_first_try"],
                "interim_accepted": d["interim_accepted"],
                "revisions_requested": d["revisions_requested"],
                "accepted_after_revision": d["accepted_after_revision"],
                "escalated_unresolved": d["escalated_unresolved"],
                "deterministic_failures": d["deterministic_failures"],
                "errors": d["errors"],
            }
