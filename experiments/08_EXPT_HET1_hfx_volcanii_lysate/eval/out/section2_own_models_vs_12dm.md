# EXPT_HET1 Module 2 — Delivered Flagship `AHA + E/E-tRNA` Atomic Models vs `PDB 12DM`

**Reference:** `PDB 12DM` (`53` polymer chains, `2` AMP ligands).

## `het1_fc_rep1` (52/53 `12DM` chains matched; missing=1, extra=3)

| Functional Group | Chains | Aligned / Ref Res | Median Glob Err (Å) | Kabsch RMSD (Å) | Exact In-Register ≤ 2 Å |
|---|---:|---:|---:|---:|---:|
| `30S_prot` | 20 | 2317 / 2425 | 0.280 | 1.260 | **99.1%** |
| `50S_prot` | 28 | 3696 / 3759 | 0.139 | 0.296 | **99.7%** |
| `AHA_HVO_2384` | 1 | 375 / 378 | 0.152 | 0.280 | **99.7%** |

**3D Spatial RNA Coverage & Chain Purity (Protein-Anchored `12DM` Frame):**

| `12DM` RNA | Ref nt | Med C4' Err (Å) | Trace ≤ 2 Å | Exact Base ≤ 2 Å | Covering Model Chains | Pure 1:1? |
|---|---:|---:|---:|---:|---|---|
| `16S_rRNA` | 1372 | 0.250 | **89.7%** | 65.5% | `BA`:787, `B2`:362, `A2`:56, `AB`:43 | NO (fragmented/mixed) |
| `23S_rRNA` | 2704 | 0.157 | **93.0%** | 79.8% | `AA`:2030, `A2`:402, `B2`:82, `E1`:23 | NO (fragmented/mixed) |
| `5S_rRNA` | 120 | 0.174 | **86.7%** | 85.0% | `A2`:70, `B2`:27, `AA`:7 | NO (fragmented/mixed) |
| `E_tRNA` | 70 | 0.951 | **68.6%** | 28.6% | `A2`:30, `B2`:20 | NO (fragmented/mixed) |
- **Mixed grab-bag RNA chains detected:** `A2` (597 nt → {'23S_rRNA': 406, '5S_rRNA': 71, '16S_rRNA': 56, 'E_tRNA': 30}); `B2` (512 nt → {'16S_rRNA': 366, '23S_rRNA': 82, '5S_rRNA': 27, 'E_tRNA': 20})

**`2 × AMP` Ligand Placement vs `12DM` (all 23 heavy atoms, OP1/2/3 symmetry-aware):**
- `Z1:1` → `12DM 0:402` (23 heavy atoms): centroid Δ = `0.347 Å`, heavy-atom RMSD = `0.732 Å` (in `AHA` frame: **`0.729 Å`**)
- `Z1:2` → `12DM 0:401` (23 heavy atoms): centroid Δ = `0.18 Å`, heavy-atom RMSD = `0.307 Å` (in `AHA` frame: **`0.313 Å`**)
- Missing `12DM` chains: `[('4', 'E_tRNA', 70)]`
- Extra/unmatched model chains: `[('A2', 'rna', 597), ('B2', 'rna', 512), ('E1', 'rna', 24)]`
- Chains with `< 85%` exact in-register ≤ 2 Å:
  - `SN→m` (`30S_prot`, id=82.6%): glob_med=`0.47 Å`, kabsch=`8.326 Å`, in_reg_2A=`82.2%`, bb_trace_2A=`82.6%`

## `het1_nc_rep1` (53/53 `12DM` chains matched; missing=0, extra=0)

| Functional Group | Chains | Aligned / Ref Res | Median Glob Err (Å) | Kabsch RMSD (Å) | Exact In-Register ≤ 2 Å |
|---|---:|---:|---:|---:|---:|
| `30S_prot` | 20 | 2398 / 2425 | 0.354 | 0.562 | **99.4%** |
| `50S_prot` | 28 | 3713 / 3759 | 0.207 | 0.358 | **99.7%** |
| `AHA_HVO_2384` | 1 | 378 / 378 | 0.209 | 0.328 | **100.0%** |

**3D Spatial RNA Coverage & Chain Purity (Protein-Anchored `12DM` Frame):**

| `12DM` RNA | Ref nt | Med C4' Err (Å) | Trace ≤ 2 Å | Exact Base ≤ 2 Å | Covering Model Chains | Pure 1:1? |
|---|---:|---:|---:|---:|---|---|
| `16S_rRNA` | 1372 | 0.402 | **94.1%** | 76.1% | `sA`:1305 | YES |
| `23S_rRNA` | 2704 | 0.274 | **96.6%** | 89.2% | `A`:2642 | YES |
| `5S_rRNA` | 120 | 0.337 | **98.3%** | 94.2% | `B`:118 | YES |
| `E_tRNA` | 70 | 1.036 | **67.1%** | 27.1% | `tE`:48 | YES |

**`2 × AMP` Ligand Placement vs `12DM` (all 23 heavy atoms, OP1/2/3 symmetry-aware):**
- `L1:401` → `12DM 0:402` (23 heavy atoms): centroid Δ = `0.107 Å`, heavy-atom RMSD = `0.707 Å` (in `AHA` frame: **`0.706 Å`**)
- `L1:402` → `12DM 0:401` (23 heavy atoms): centroid Δ = `0.188 Å`, heavy-atom RMSD = `0.666 Å` (in `AHA` frame: **`0.659 Å`**)

