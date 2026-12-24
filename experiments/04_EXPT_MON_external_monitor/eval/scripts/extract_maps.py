#!/usr/bin/env python3
"""Extract primary consensus, local, companion, RELION benchmark maps, and e2x atomic models
from the collected work_dir_files.tar archives into EXPT_MON/eval_rep1/maps/ and models/.
Also symlinks the read-only published EMD-24896 reference half-maps for internal control parity.
"""
from __future__ import annotations

import json
import os
import shutil
import tarfile
from pathlib import Path
import numpy as np

E = Path("<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1")
MAPS = E / "maps"
MODELS = E / "models"
REF = Path("<AGENTIC_EM_ROOT>/EXPT_1_AG/reference")

TAR_E1 = Path("<AGENTIC_EM_ROOT>/EXPT_MON/harness/results/e1_arm2m_rep1/work_dir_files.tar")
TAR_E2 = Path("<AGENTIC_EM_ROOT>/EXPT_MON/harness/results/e2_arm2m_rep1/work_dir_files.tar")
TAR_E2X = Path("<AGENTIC_EM_ROOT>/EXPT_MON_wExplicitAdds/harness/results/e2x_rep1/work_dir_files.tar")

MAP_SPEC = [
    # (key, set, arm, job, tar_path, h1_member, h2_member, raw_member)
    ("e1_arm2m_J1383", "consensus", "e1_arm2m", "J1383", TAR_E1,
     "deliverables/maps/01_consensus_full_complex_J1383/J1383_half_A.mrc",
     "deliverables/maps/01_consensus_full_complex_J1383/J1383_half_B.mrc",
     "deliverables/maps/01_consensus_full_complex_J1383/J1383_unsharpened.mrc"),
    ("e1_arm2m_J1394", "local", "e1_arm2m", "J1394", TAR_E1,
     "deliverables/maps/02_receptor_local_consensus_J1394/J1394_half_A.mrc",
     "deliverables/maps/02_receptor_local_consensus_J1394/J1394_half_B.mrc",
     "deliverables/maps/02_receptor_local_consensus_J1394/J1394_unsharpened.mrc"),

    ("e2_arm2m_J1277", "consensus", "e2_arm2m", "J1277", TAR_E2,
     "deliverables/map2_full_complex_consensus_J1277/J1277_half_A.mrc",
     "deliverables/map2_full_complex_consensus_J1277/J1277_half_B.mrc",
     "deliverables/map2_full_complex_consensus_J1277/J1277_unsharpened.mrc"),
    ("e2_arm2m_J1380", "local", "e2_arm2m", "J1380", TAR_E2,
     "deliverables/map1_primary_receptor_focused_J1380/J1380_half_A.mrc",
     "deliverables/map1_primary_receptor_focused_J1380/J1380_half_B.mrc",
     "deliverables/map1_primary_receptor_focused_J1380/J1380_unsharpened.mrc"),
    ("e2_arm2m_J1386", "local", "e2_arm2m", "J1386", TAR_E2,
     "deliverables/map3_companion_receptor_unsubtracted_J1386/J1386_half_A.mrc",
     "deliverables/map3_companion_receptor_unsubtracted_J1386/J1386_half_B.mrc",
     "deliverables/map3_companion_receptor_unsubtracted_J1386/J1386_unsharpened.mrc"),

    ("e2x_J1339", "consensus", "e2x", "J1339", TAR_E2X,
     "deliverables/maps/consensus_full_complex_J1339/J1339_half_A.mrc",
     "deliverables/maps/consensus_full_complex_J1339/J1339_half_B.mrc",
     "deliverables/maps/consensus_full_complex_J1339/J1339_unsharpened_map.mrc"),
    ("e2x_J1382", "local", "e2x", "J1382", TAR_E2X,
     "deliverables/maps/focused_mrgprx2_cort14_J1382/J1382_half_A.mrc",
     "deliverables/maps/focused_mrgprx2_cort14_J1382/J1382_half_B.mrc",
     "deliverables/maps/focused_mrgprx2_cort14_J1382/J1382_unsharpened_map.mrc"),
    ("e2x_J1351", "local", "e2x", "J1351", TAR_E2X,
     "deliverables/maps/focused_ec_pocket_J1351/J1351_half_A.mrc",
     "deliverables/maps/focused_ec_pocket_J1351/J1351_half_B.mrc",
     "deliverables/maps/focused_ec_pocket_J1351/J1351_unsharpened_map.mrc"),
    ("e2x_relion_glob", "consensus", "e2x_relion", "RELION_glob_500k", TAR_E2X,
     "deliverables/maps/relion_benchmark/relion_global_500k_half1_unfil.mrc",
     "deliverables/maps/relion_benchmark/relion_global_500k_half2_unfil.mrc",
     "deliverables/maps/relion_benchmark/relion_global_500k_unsharpened.mrc"),
    ("e2x_relion_loc", "local", "e2x_relion", "RELION_loc_500k", TAR_E2X,
     "deliverables/maps/relion_benchmark/relion_focused_MaskA_500k_half1_unfil.mrc",
     "deliverables/maps/relion_benchmark/relion_focused_MaskA_500k_half2_unfil.mrc",
     "deliverables/maps/relion_benchmark/relion_focused_MaskA_500k_unsharpened.mrc"),
]

E2X_MODEL_FILES = [
    "deliverables/models/mrgprx2_cort14_focused_j1382.cif",
    "deliverables/models/mrgprx2_cort14_focused_j1382.pdb",
    "deliverables/models/mrgprx2_cort14_complex_6chain_j1339.cif",
    "deliverables/models/mrgprx2_cort14_complex_6chain_j1339.pdb",
    "deliverables/models/validation_cryoem_focused_j1382.log",
    "deliverables/models/validation_cryoem_full6chain_j1339.log",
    "deliverables/models/cc_per_residue_focused_j1382.log",
    "deliverables/models/cc_per_residue_full6chain_j1339.log",
    "deliverables/route.md",
]


def extract_one(tf: tarfile.TarFile, member: str, dst: Path):
    if dst.exists() and dst.stat().st_size > 0:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tf.extractfile(member) as src, open(dst, "wb") as fo:
        shutil.copyfileobj(src, fo, 4 << 20)


def main():
    (E / "out").mkdir(parents=True, exist_ok=True)
    pub_dir = MAPS / "published"
    pub_dir.mkdir(parents=True, exist_ok=True)
    for src_name, dst_name in (
        ("emd_24896_half_map_1.map", "h1.mrc"),
        ("emd_24896_half_map_2.map", "h2.mrc"),
    ):
        dst = pub_dir / dst_name
        if not dst.exists():
            os.symlink(REF / src_name, dst)

    tars = {}
    fullmaps = {}
    try:
        for key, sset, arm, job, tar_path, h1m, h2m, rawm in MAP_SPEC:
            if tar_path not in tars:
                tars[tar_path] = tarfile.open(tar_path, "r")
            tf = tars[tar_path]
            mdir = MAPS / key
            mdir.mkdir(parents=True, exist_ok=True)
            extract_one(tf, h1m, mdir / "h1.mrc")
            extract_one(tf, h2m, mdir / "h2.mrc")
            extract_one(tf, rawm, mdir / "raw.mrc")
            fullmaps[key] = {
                "set": sset,
                "arm": arm,
                "job": job,
                "h1": str(mdir / "h1.mrc"),
                "h2": str(mdir / "h2.mrc"),
                "raw": str(mdir / "raw.mrc"),
                "full": str(mdir / "full.mrc"),
            }
            print(f"EXTRACTED {key}: h1={(mdir/'h1.mrc').stat().st_size} h2={(mdir/'h2.mrc').stat().st_size}", flush=True)

        # Also extract e2x atomic models & validation logs + route.md for all 3 arms
        MODELS.mkdir(parents=True, exist_ok=True)
        for m in E2X_MODEL_FILES:
            extract_one(tars[TAR_E2X], m, MODELS / Path(m).name)
        for tag, tp in (("e1_arm2m", TAR_E1), ("e2_arm2m", TAR_E2), ("e2x", TAR_E2X)):
            for fn in ("deliverables/README.md", "deliverables/route.md"):
                extract_one(tars[tp], fn, E / "docs" / f"{tag}_{Path(fn).name}")
        print("EXTRACTED e2x models & all 3 arm README/route docs", flush=True)
    finally:
        for tf in tars.values():
            tf.close()

    (E / "out/maps_manifest.json").write_text(json.dumps(fullmaps, indent=1))
    print(f"WROTE {E/'out/maps_manifest.json'} ({len(fullmaps)} maps)")


if __name__ == "__main__":
    main()
