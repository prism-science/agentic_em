# No-context condition — EXPT_HET1 (*Haloferax volcanii* DS2 clarified cell lysate)

Mirrors `EXPT_2` (`EXPT_2/SETUP_NOTES.md`) and `EXPT_MON_VAL` (`arm2mv`): removes the
entire guidance library and all four source publications while keeping the unbiased
scientific goal (no complex-type hints in shared prompts), mandatory high-resolution
atomic modeling/de novo proteome-ID requirement, purpose-driven multi-tool suite
(`Leopard-EM`, `cryoDRGN`, `RELION` standard & `--blush`, `cryoFILTER`/`Topaz`/
`crYOLO`, `ModelAngelo` + `HMMER`/`BLASTP`, `Phenix`), unbiased whole-organism
reference sequences (`../sequences/`: `UP000008243` proteome + RefSeq `rna_from_genomic.fna`),
starting micrographs (`initial_processing` W1 in `P6`), and fan-out width (`15` task
specialists + `new-task-specialist`) identical to `full_context`.

## Differences from `full_context` (the experimental manipulation)

| Component | `full_context` | `no_context` |
|---|---|---|
| `guidance/` (4 forms + 4 source PDFs/texts) | Present (`~34k` rendered + `38.8k` source words) | **Absent** |
| `charter.md` | Full charter with "The background material" paragraph | Byte-identical except sanctioned removal of library/paper references (verified by `verify_libraries.py`) |
| Kickoff prompt | `full_context/templates/KICKOFF.txt` | `no_context/templates/KICKOFF_MINIMAL.md` (names *Hfx. volcanii* DS2 lysate + prep + Krios/K3 params + `sequences/`; zero papers, zero route hints) |
| Specialist roster (`arm2`, `arm2m`, `arm2mv`) | 15 named task specialists (`P01`–`P15`) + `new-task-specialist` | 15 neutral slots (`task-specialist-01..15`) + `new-task-specialist` (lead assigns areas at first delegation) |
| De-identification (`deident_spec.yaml`) | OFF | **ON** (`/project`, `/data/movies`, display name `DATASET_2`, neutral CryoSPARC project `P6` / `initial_processing`, outbound leak scan enabled) |
