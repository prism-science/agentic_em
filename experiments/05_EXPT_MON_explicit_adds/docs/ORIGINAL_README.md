# EXPT_MON_wExplicitAdds — EXPT_2 + External Monitor + Explicit Model & Multi-Tool Requirements

An isolated EXPT_2 variant using the exact same Antigravity CLI (`agy` `1.5.25`) + **Gemini 4 Neon (High)** (`gemini-4-neon-high`) Arm2 + External Supervisory Monitor harness as `EXPT_MON`, with two explicit additions to the charter, kickoff, automated hand-in check, and External Monitor enforcement:

1. **Mandatory Atomic Model Building, Phenix Refinement, & Model-Guided Map Improvement:**
   - Given the 6 chain sequences in `sequences/`, the team **must** build (or thoroughly attempt and document) an atomic model covering **at minimum MRGPRX2 + cortistatin-14** (full 6-chain complex preferred).
   - Must refine the model with **Phenix** (or equivalent installed CCP4/REFMAC5 tool), **use model quality to improve the map** (e.g., model-guided local refinement/FSC masks, focused subtraction/classification, loop diagnostics), and report full validation statistics (coverage, `CC_mask`/`CC_box`/`CC_volume`, per-chain/peptide CC, `d_model`/`d_FSC_model`, MolProbity/geometry, B-factors).
   - `handin.py` deterministically requires at least one non-empty `.cif`, `.mmcif`, or `.pdb` file under `deliverables/` alongside the full map/half-map/mask/FSC/notebook/README/route deliverables.
2. **Mandatory Multi-Tool Exploration:**
   - Must actively try and benchmark installed external tools across stages rather than staying CryoSPARC-only:
     - **Picking / curation:** Topaz, crYOLO, or cryoFILTER alongside CryoSPARC blob/template picking.
     - **3D heterogeneity:** cryoDRGN (and/or RELION 3D classification) alongside CryoSPARC 3D classification / hetero refinement.
     - **3D refinement:** RELION (`relion_refine` / `relion_refine_mpi`) alongside CryoSPARC NU/local refinement.
     - **Post-processing & modeling:** DeepEMhancer / EMReady / LocScale / `phenix.auto_sharpen` / `relion_postprocess` alongside Phenix / CCP4 modeling.
   - The External Monitor automatically tracks live per-tool call counts, stage coverage, and `.cif`/`.pdb` files in `01_DIGEST.md` Sections `1b` and `1c`, steering the orchestrator if it skips external tools or atomic model building/refinement.

## Isolation from `EXPT_MON` and Prior Experiments

| Resource | `EXPT_MON_wExplicitAdds` |
|---|---|
| Run names | `e2x_rep1..3` (test: `test_e2x`) |
| CryoSPARC workspace (`P4`) | `monx_e2x_rep1..3` (`monx_test_e2x`) |
| Pod / StatefulSet | `cryosparc-worker-monx2-0` (2× H200; test: `cryosparc-worker-monxst-0`) |
| CryoSPARC Lane | `mon_e2x` (test: `mon_xst`) |
| Pod Sandbox UIDs | `34101..34103` (test: `34401`) |
| ConfigMap | `agentic-em-monx-pod-scripts` |
| PRISM `$WORK_DIR` | `/mnt/diffuse-shared/agentic_EM/EXPT_MON_wExplicitAdds/runs/<run>` |
| Local sockets (`<= 102 B`) | `EXPT_MON_wExplicitAdds/r/{g,e,m,x,d,y}-<run>.sock` |
| Systemd user units | `agentic-em-monx-{gateway,monitor,launcher}.service` |
