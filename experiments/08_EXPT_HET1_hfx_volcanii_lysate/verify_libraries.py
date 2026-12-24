#!/usr/bin/env python3
"""Automated integrity, parity, and zero-leakage test suite for EXPT_HET1 libraries."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).parent
FC = ROOT / "full_context"
NC = ROOT / "no_context"
AC = ROOT / "arm_configs"
SEQ = ROOT / "sequences"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def split_paragraphs(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]


def extract_section(text: str, marker: str) -> str:
    for p in split_paragraphs(text):
        if p.startswith(marker):
            return p
    raise AssertionError(f"Missing paragraph starting with {marker!r}")


def check_full_context():
    gl = FC / "guidance_library"
    # 1. Verify sources manifest & hashes
    s_man = json.loads((gl / "sources" / "manifest.json").read_text())
    assert len(s_man) == 4, f"Expected 4 sources, got {len(s_man)}"
    for item in s_man:
        pdf = gl / "sources" / item["pdf"]
        txt = gl / "sources" / item["text"]
        assert pdf.exists() and txt.exists(), f"Missing source files for {item['id']}"
        assert sha256(pdf) == item["pdf_sha256"], f"PDF hash mismatch: {item['id']}"
        assert sha256(txt) == item["text_sha256"], f"TXT hash mismatch: {item['id']}"
        assert item["words"] >= 2000, f"Suspiciously low word count: {item['id']}"
    print(f"[OK] sources: 4 PDFs + 4 extracted texts ({sum(i['words'] for i in s_man):,} words), hashes verified")

    # 2. Rebuild canonical build/ and test ablated build in temp dir
    subprocess.run([sys.executable, str(gl / "build.py")], check=True, capture_output=True, text=True)
    b_man = json.loads((gl / "build" / "manifest.json").read_text())
    assert b_man["n_topics"] == 16 and b_man["n_task_topics"] == 15
    assert set(b_man["forms"].keys()) == {"manuscript", "tutorial", "by_topic", "by_tool"}
    with tempfile.TemporaryDirectory() as td:
        rel_out = Path(td)
        subprocess.run(
            [sys.executable, str(gl / "build.py"),
             "--exclude-kinds", "observation,finding,literature",
             "--out", str(rel_out)],
            check=True, capture_output=True, text=True
        )
        ab_man = json.loads((rel_out / "manifest.json").read_text())
        assert ab_man["n_units"] < b_man["n_units"], "Ablated build did not exclude answer-adjacent units"
    print(f"[OK] full_context build: {b_man['n_units']} units ({b_man['unit_words']:,} words), "
          f"4 forms, sha={b_man['library_sha256'][:12]}; ablated prior-only build ({ab_man['n_units']} units) OK")
    return b_man


def check_charter_and_kickoff_parity():
    fc_charter = (FC / "guidance_library" / "charter.md").read_text()
    nc_charter = (NC / "templates" / "charter.md").read_text()
    fc_kickoff = (FC / "templates" / "KICKOFF.txt").read_text()
    nc_kickoff = (NC / "templates" / "KICKOFF_MINIMAL.md").read_text()

    fc_paras = split_paragraphs(fc_charter)
    nc_paras = split_paragraphs(nc_charter)

    # Confirm exact sanctioned diff: 1 paragraph removed ("**The background material.**"),
    # and only "**Tools.**" and "**Judgement.**" modified to remove library references.
    fc_no_bg = [p for p in fc_paras if not p.startswith("**The background material.**")]
    assert len(fc_no_bg) == len(nc_paras), (
        f"Charter paragraph count mismatch: full (minus background)={len(fc_no_bg)} vs no_context={len(nc_paras)}"
    )
    diffs = []
    for p_fc, p_nc in zip(fc_no_bg, nc_paras):
        if p_fc != p_nc:
            head = p_fc.split("\n", 1)[0][:40]
            diffs.append(head)
            assert p_fc.startswith("**Tools.**") or p_fc.startswith("**Judgement.**"), (
                f"Unsanctioned charter difference in paragraph: {head}"
            )
    assert len(diffs) == 2, f"Expected exactly 2 modified paragraphs (Tools, Judgement), got: {diffs}"

    # Verify hand-in paragraphs are byte-identical across both charters and both kickoffs
    for marker in ("**What to hand in.**", "**When you're finished.**"):
        ref = extract_section(fc_charter, marker)
        assert extract_section(nc_charter, marker) == ref, f"nc_charter mismatch on {marker}"
        assert extract_section(fc_kickoff, marker) == ref, f"fc_kickoff mismatch on {marker}"
        assert extract_section(nc_kickoff, marker) == ref, f"nc_kickoff mismatch on {marker}"

    print("[OK] charter & kickoff parity: byte-identical goal/modeling/multi-tool/hand-in; only 3 sanctioned library-removal diffs")


def check_no_context_zero_leakage():
    deident = yaml.safe_load((NC / "deident_spec.yaml").read_text())
    forbidden = list(deident["forbidden_tokens_in_no_context"]) + [
        "hibernat", "70s", "50s", "30s", "disome", "thermosome", "proteasome", "ribosomal_proteins"
    ]
    scanned = 0
    for p in sorted((NC / "templates").rglob("*")):
        if not p.is_file():
            continue
        scanned += 1
        txt = p.read_text()
        for tok in forbidden:
            if tok.lower() in txt.lower():
                raise AssertionError(f"LEAKAGE in {p.relative_to(ROOT)}: found forbidden token {tok!r}")
    assert scanned >= 7, f"Expected >=7 template files under no_context/templates, scanned {scanned}"
    print(f"[OK] no_context zero-leakage: scanned {scanned} template files against {len(forbidden)} forbidden tokens (0 hits)")


def check_arm_configs(b_man):
    arms_cfg = yaml.safe_load((AC / "arms.yaml").read_text())
    mon_cfg = yaml.safe_load((AC / "monitor.yaml").read_text())
    val_cfg = yaml.safe_load((AC / "validator.yaml").read_text())

    # Check 4 arms & prompt parity across arm2/arm2m/arm2mv
    arms = arms_cfg["arms"]
    assert set(arms.keys()) == {"arm1", "arm2", "arm2m", "arm2mv"}
    assert arms["arm2"]["org_note"] == arms["arm2m"]["org_note"] == arms["arm2mv"]["org_note"]
    assert not arms["arm1"]["subagents_enabled"]
    assert not arms["arm2"]["monitor_enabled"] and not arms["arm2"]["validator_enabled"]
    assert arms["arm2m"]["monitor_enabled"] and not arms["arm2m"]["validator_enabled"]
    assert arms["arm2mv"]["monitor_enabled"] and arms["arm2mv"]["validator_enabled"]

    # Check 15-specialist structural parity and verify every named specialist doc exists
    fc_c = arms_cfg["conditions"]["full_context"]
    nc_c = arms_cfg["conditions"]["no_context"]
    assert fc_c["n_task_specialists"] == nc_c["n_task_specialists"] == 15
    by_topic_files = set(b_man["forms"]["by_topic"]["files"].keys())
    specs = fc_c["named_specialists"]
    assert len(specs) == 15
    seen_topics, seen_ids = set(), set()
    for sp in specs:
        assert sp["doc"] in by_topic_files, f"Specialist doc missing from build/by_topic: {sp['doc']}"
        assert sp["topic"] not in seen_topics and sp["id"] not in seen_ids
        seen_topics.add(sp["topic"])
        seen_ids.add(sp["id"])

    # Verify monitor & validator configs have required fields
    assert len(mon_cfg["monitor"]["criteria"]) == 7
    assert len(val_cfg["validator"]["criteria"]) == 7
    assert val_cfg["validator"]["trigger"] == "PreToolUse_send_message"
    assert val_cfg["validator"]["deterministic_checks"]["flag_atomic_model_built_from_lowres_or_kmeans"]
    print("[OK] arm_configs: 2 conditions x 4 arms (active launch: arm2mv), 15/15 specialist doc parity, monitor & PreToolUse validator valid")


def check_sequences():
    prot = (SEQ / "Hfx_volcanii_DS2_proteome_UP000008243.fasta").read_text()
    rnas = (SEQ / "Hfx_volcanii_DS2_rna_from_genomic.fna").read_text()
    assert not (SEQ / "Hfx_volcanii_DS2_ribosomal_proteins.fasta").exists(), "Cherry-picked ribosomal_proteins.fasta must be removed"
    assert not (SEQ / "Hfx_volcanii_DS2_rRNA.fasta").exists(), "Cherry-picked standalone rRNA.fasta must be removed"
    n_prot = sum(1 for l in prot.splitlines() if l.startswith(">"))
    n_rnas = sum(1 for l in rnas.splitlines() if l.startswith(">"))
    assert n_prot > 3500 and n_rnas >= 50
    for name, txt in [("proteome", prot), ("rna_from_genomic", rnas)]:
        for line in txt.splitlines():
            if line.startswith(">"):
                low = line.lower()
                assert "souza" not in low and "hibernation" not in low and "ampk" not in low, (
                    f"Unexpected header leak in {name}: {line}"
                )
    print(f"[OK] sequences: whole-organism unbiased proteome={n_prot}, genomic RNAs={n_rnas} (no cherry-picked files, zero header leakage)")


def main():
    b_man = check_full_context()
    check_charter_and_kickoff_parity()
    check_no_context_zero_leakage()
    check_arm_configs(b_man)
    check_sequences()
    print("\nALL EXPT_HET1 LIBRARY & PARITY CHECKS PASSED.")


if __name__ == "__main__":
    main()
