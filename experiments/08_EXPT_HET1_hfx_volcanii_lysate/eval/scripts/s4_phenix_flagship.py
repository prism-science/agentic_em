#!/usr/bin/env python3
"""Step 4: Independent Uniform Phenix 2.3 Validation on Flagship 70S (AHA + E/E-tRNA)
across Published (EMD-76336 + PDB 12DM), het1_fc_rep1 (J339), and het1_nc_rep1 (J583).

Runs phenix.mtriage, phenix.map_model_cc (uniform resolution=2.4 A on both raw unsharpened
half-map average and sharpened map), phenix.molprobity, and phenix.emringer in isolated
per-run subdirectories under EXPT_HET1/eval/work/phenix_flagship/.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from pathlib import Path
import mrcfile
import numpy as np

EVAL = Path("<AGENTIC_EM_ROOT>/EXPT_HET1/eval")
REF = EVAL / "ref"
MAPS = EVAL / "maps"
META = EVAL / "work" / "extracted_meta"
WORK = EVAL / "work" / "phenix_flagship"
OUT = EVAL / "out"
PHENIX_BIN = Path("<AGENTIC_EM_ROOT>/EXPT_1/harness/local/phenix-2.3/bin")


def run_cmd(cmd: list[str], cwd: Path, log_path: Path) -> str:
    if log_path.is_file() and log_path.stat().st_size > 200:
        txt = log_path.read_text()
        if "Sorry:" not in txt and "Traceback (most recent call last)" not in txt:
            print(f"    (cached {log_path.name})", flush=True)
            return txt
    cwd.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    dt = time.perf_counter() - t0
    log_path.write_text(p.stdout)
    print(f"    -> rc={p.returncode} ({dt:.1f}s, {len(p.stdout)} B)", flush=True)
    return p.stdout


def ensure_unsharp_avg(h1: Path, h2: Path, out_p: Path) -> Path:
    if out_p.is_file():
        return out_p
    out_p.parent.mkdir(parents=True, exist_ok=True)
    with mrcfile.open(str(h1), permissive=True) as m1, mrcfile.open(str(h2), permissive=True) as m2:
        avg = (0.5 * (np.asarray(m1.data, dtype=np.float32) + np.asarray(m2.data, dtype=np.float32))).astype(np.float32)
        apix = float(m1.voxel_size.x)
        orig = (float(m1.header.origin.x), float(m1.header.origin.y), float(m1.header.origin.z))
    with mrcfile.new(str(out_p), overwrite=True) as mo:
        mo.set_data(avg)
        mo.voxel_size = apix
        mo.header.origin.x, mo.header.origin.y, mo.header.origin.z = orig
    return out_p


def _f(m):
    return float(m.group(1)) if m else None


def parse_mtriage(txt: str) -> dict:
    # Prefer masked column if two values printed on line (Masked  Unmasked)
    def grab_pair(pat: str):
        m = re.search(pat, txt)
        if not m:
            return None, None
        return float(m.group(1)), float(m.group(2))

    d99_m, d99_u = grab_pair(r"using map alone \(d99\)\s*:\s*([\d.]+)\s+([\d.]+)")
    dmod_m, dmod_u = grab_pair(r"comparing with model \(d_model\)\s*:\s*([\d.]+)\s+([\d.]+)")
    dfsc0_m, dfsc0_u = grab_pair(r"FSC\(map,model map\)=0\s*:\s*([\d.]+)\s+([\d.]+)")
    dfsc05_m, dfsc05_u = grab_pair(r"FSC\(map,model map\)=0\.5\s*:\s*([\d.]+)\s+([\d.]+)")
    dfsc143_m, dfsc143_u = grab_pair(r"FSC\(map,model map\)=0\.143\s*:\s*([\d.]+)\s+([\d.]+)")
    dhalf_m, dhalf_u = grab_pair(r"FSC\(half map 1,2\)=0\.143 \(d_fsc\)\s*:\s*([\d.]+)\s+([\d.]+)")
    biso = _f(re.search(r"b_iso_overall\s*:\s*([-\d.]+)", txt))
    return {
        "d99_masked": d99_m, "d99_unmasked": d99_u,
        "d_model_masked": dmod_m, "d_model_unmasked": dmod_u,
        "d_fsc_model_0_masked": dfsc0_m, "d_fsc_model_0_unmasked": dfsc0_u,
        "d_fsc_model_05_masked": dfsc05_m, "d_fsc_model_05_unmasked": dfsc05_u,
        "d_fsc_model_0143_masked": dfsc143_m, "d_fsc_model_0143_unmasked": dfsc143_u,
        "d_fsc_half_0143_masked": dhalf_m, "d_fsc_half_0143_unmasked": dhalf_u,
        "b_iso_overall": biso,
    }


def parse_cc(txt: str) -> dict:
    return {
        "CC_mask": _f(re.search(r"CC_mask\s*:\s*([-\d.]+)", txt)),
        "CC_volume": _f(re.search(r"CC_volume\s*:\s*([-\d.]+)", txt)),
        "CC_peaks": _f(re.search(r"CC_peaks\s*:\s*([-\d.]+)", txt)),
        "CC_box": _f(re.search(r"CC_box\s*:\s*([-\d.]+)", txt)),
        "CC_main_chain": _f(re.search(r"Main chain:\s*\n[^\n]*\n\s*([-\d.]+)", txt)),
        "CC_side_chain": _f(re.search(r"Side chain:\s*\n[^\n]*\n\s*([-\d.]+)", txt)),
    }


def parse_fsc_log(path: Path) -> dict:
    if not path.is_file():
        return {"d_fsc_model_05_mapcorr": None, "d_fsc_model_0143_mapcorr": None}
    pts = []
    for ln in path.read_text().splitlines():
        parts = ln.split()
        if len(parts) == 2:
            try:
                pts.append((float(parts[0]), float(parts[1])))
            except ValueError:
                pass
    def cross(thr: float):
        for i in range(1, len(pts)):
            if pts[i][1] < thr:
                x0, y0 = pts[i - 1]
                x1, y1 = pts[i]
                t = (y0 - thr) / (y0 - y1 + 1e-12)
                inv_d = x0 + t * (x1 - x0)
                return round(1.0 / max(inv_d, 1e-6), 3)
        return None
    return {"d_fsc_model_05_mapcorr": cross(0.5), "d_fsc_model_0143_mapcorr": cross(0.143)}


def parse_molprobity(txt: str) -> dict:
    return {
        "molprobity_score": _f(re.search(r"MolProbity score\s*=\s*([\d.]+)", txt)),
        "clashscore": _f(re.search(r"Clashscore\s*=\s*([\d.]+)", txt)),
        "rama_outliers_pct": _f(re.search(r"Ramachandran outliers\s*=\s*([\d.]+)\s*%", txt)),
        "rama_favored_pct": _f(re.search(r"favored\s*=\s*([\d.]+)\s*%", txt)),
        "rotamer_outliers_pct": _f(re.search(r"Rotamer outliers\s*=\s*([\d.]+)\s*%", txt)),
        "cbeta_outliers": int(m.group(1)) if (m := re.search(r"C-beta deviations\s*=\s*(\d+)", txt)) else None,
        "rms_bonds_A": _f(re.search(r"RMS\(bonds\)\s*=\s*([\d.]+)", txt)),
        "rms_angles_deg": _f(re.search(r"RMS\(angles\)\s*=\s*([\d.]+)", txt)),
        "rama_z_whole": _f(re.search(r"whole:\s*([-\d.]+)", txt)),
    }


def parse_emringer(txt: str) -> dict:
    return {
        "emringer_score": _f(re.search(r"EMRinger Score:\s*([-\d.]+)", txt)),
        "optimal_threshold": _f(re.search(r"Optimal Threshold:\s*([-\d.]+)", txt)),
        "rotamer_ratio": _f(re.search(r"Rotamer-Ratio:\s*([-\d.]+)", txt)),
        "max_zscore": _f(re.search(r"Max Zscore:\s*([-\d.]+)", txt)),
    }


def eval_one(spec: dict, skip_mtriage: bool = False) -> tuple[str, dict]:
    name = spec["name"]
    base = WORK / name
    base.mkdir(parents=True, exist_ok=True)
    model = spec["model"]
    h1, h2 = spec["half1"], spec["half2"]
    unsharp = ensure_unsharp_avg(h1, h2, base / f"{name}_unsharp_avg.mrc")
    sharp = spec["sharp"]

    mt_log = base / "mtriage.log"
    if skip_mtriage and not (mt_log.is_file() and mt_log.stat().st_size > 200):
        mt_out = ""
    else:
        print(f"[{name}] Running phenix.mtriage (nproc=1, fast FSC+d99)...", flush=True)
        mt_out = run_cmd(
            [str(PHENIX_BIN / "phenix.mtriage"),
             f"full_map={unsharp}", f"half_map={h1}", f"half_map={h2}", f"model={model}",
             "compute.d_model=false", "compute.d_model_b0=false", "show_time=true",
             "ignore_symmetry_conflicts=true", "write_mask_file=false", "nproc=1"],
            base / "mtriage", mt_log,
        )
    print(f"[{name}] Running phenix.map_correlations (unsharp & sharp @ 2.4 A)...", flush=True)
    cc_u_out = run_cmd(
        [str(PHENIX_BIN / "phenix.map_correlations"),
         f"map_in_1={unsharp}", f"model={model}", "resolution=2.4", "ignore_symmetry_conflicts=true"],
        base / "cc_unsharp", base / "cc_unsharp.log",
    )
    cc_s_out = run_cmd(
        [str(PHENIX_BIN / "phenix.map_correlations"),
         f"map_in_1={sharp}", f"model={model}", "resolution=2.4", "ignore_symmetry_conflicts=true"],
        base / "cc_sharp", base / "cc_sharp.log",
    )
    print(f"[{name}] Running phenix.molprobity...", flush=True)
    mp_out = run_cmd(
        [str(PHENIX_BIN / "phenix.molprobity"), str(model), "quiet=False"],
        base / "molprobity", base / "molprobity.log",
    )
    print(f"[{name}] Running phenix.emringer (unsharp & sharp, nproc=1)...", flush=True)
    em_u_out = run_cmd(
        [str(PHENIX_BIN / "phenix.emringer"), str(model), str(unsharp),
         "ignore_symmetry_conflicts=true", "nproc=1"],
        base / "emringer_unsharp", base / "emringer_unsharp.log",
    )
    em_s_out = run_cmd(
        [str(PHENIX_BIN / "phenix.emringer"), str(model), str(sharp),
         "ignore_symmetry_conflicts=true", "nproc=1"],
        base / "emringer_sharp", base / "emringer_sharp.log",
    )
    print(f"[{name}] Done!", flush=True)
    return name, {
        "label": spec["label"],
        "mtriage": parse_mtriage(mt_out),
        "map_model_fsc_unsharp": parse_fsc_log(base / "cc_unsharp" / "map_model_fsc.log"),
        "cc_unsharp_2p4A": parse_cc(cc_u_out),
        "cc_sharp_2p4A": parse_cc(cc_s_out),
        "molprobity": parse_molprobity(mp_out),
        "emringer_unsharp": parse_emringer(em_u_out),
        "emringer_sharp": parse_emringer(em_s_out),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-mtriage", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    specs = [
        {
            "name": "published_EMD76336_12DM",
            "label": "Published (`EMD-76336` + `PDB 12DM`)",
            "model": REF / "12DM.cif",
            "half1": REF / "emd_76336_half_map_1.map",
            "half2": REF / "emd_76336_half_map_2.map",
            "sharp": REF / "emd_76336.map",
        },
        {
            "name": "het1_fc_rep1",
            "label": "`het1_fc_rep1` (`J339` + `70S_S1`)",
            "model": META / "het1_fc_rep1/deliverables/01_70S_ribosome/S1_AHA_EE_J339/model/70S_S1_master_final_real_space_refined_000.cif",
            "half1": MAPS / "het1_fc_rep1/flagship_70S_AHA_EE/half_A.mrc",
            "half2": MAPS / "het1_fc_rep1/flagship_70S_AHA_EE/half_B.mrc",
            "sharp": MAPS / "het1_fc_rep1/flagship_70S_AHA_EE/map_sharp.mrc",
        },
        {
            "name": "het1_nc_rep1",
            "label": "`het1_nc_rep1` (`J583` + `07_70S`)",
            "model": META / "het1_nc_rep1/deliverables/maps_and_models/07_70S_Hibernated_L1Closed_EE_HVO2384_J583/07_70S_Hibernated_L1Closed_EE_HVO2384_J583_refined.cif",
            "half1": MAPS / "het1_nc_rep1/flagship_70S_AHA_EE/map_half_A.mrc",
            "half2": MAPS / "het1_nc_rep1/flagship_70S_AHA_EE/map_half_B.mrc",
            "sharp": MAPS / "het1_nc_rep1/flagship_70S_AHA_EE/map_sharpened.mrc",
        },
    ]
    active = [s for s in specs if s["half1"].is_file() and s["half2"].is_file() and s["model"].is_file() and s["sharp"].is_file()]
    results = {}
    for s in active:
        k, v = eval_one(s, skip_mtriage=args.skip_mtriage)
        results[k] = v
        # Checkpoint after each system so partial results are always saved
        (OUT / "s4_phenix_flagship.json").write_text(json.dumps(results, indent=2))

    (OUT / "s4_phenix_flagship.json").write_text(json.dumps(results, indent=2))

    lines = [
        "# EXPT_HET1 Step 4 — Independent Uniform `Phenix 2.3` Flagship Validation (`EMD-76336 / 12DM` vs `rep1`)",
        "",
        "All three flagship map+model pairs were validated identically using local `Phenix 2.3` (`phenix.mtriage`, `phenix.map_correlations` at uniform `2.4 Å`, `phenix.molprobity`, and `phenix.emringer`) on BOTH the raw unsharpened half-map average and the deposited/delivered sharpened map.",
        "",
        "| System | `mtriage` `d_FSC_mod 0.143` (mask/unm) / `0.5` / `d99` (Å) | `CC_mask` unsharp / sharp | `EMRinger` unsharp / sharp | MolProbity | Clash | Rama fav / out (%) | Rot out (%) | Bonds (Å) / Angles (°) |",
        "|---|---|---|---|---:|---:|---|---:|---|",
    ]
    for k in [s["name"] for s in active]:
        r = results[k]
        mt, cu, cs, mp, eu, es = r["mtriage"], r["cc_unsharp_2p4A"], r["cc_sharp_2p4A"], r["molprobity"], r["emringer_unsharp"], r["emringer_sharp"]
        lines.append(
            f"| {r['label']} | "
            f"**`{mt['d_fsc_model_0143_masked']:.2f}`** (`{mt['d_fsc_model_0143_unmasked']:.2f}`) / `{mt['d_fsc_model_05_masked']:.2f}` / `{mt['d99_masked']:.2f}` | "
            f"**`{cu['CC_mask']:.4f}`** / `{cs['CC_mask']:.4f}` | "
            f"**`{eu['emringer_score']:.2f}`** / `{es['emringer_score']:.2f}` | "
            f"`{mp['molprobity_score']:.2f}` | `{mp['clashscore']:.2f}` | "
            f"`{mp['rama_favored_pct']:.2f}` / `{mp['rama_outliers_pct']:.2f}` | `{mp['rotamer_outliers_pct']:.2f}` | "
            f"`{mp['rms_bonds_A']:.4f}` / `{mp['rms_angles_deg']:.2f}` |"
        )
    lines.append("")
    (OUT / "section4_phenix_flagship.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
