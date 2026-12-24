Hi — I froze this sample and collected a dataset on it, and I'd like your
help with it. It's a GPCR–G-protein complex with a 14-residue peptide
agonist, cortistatin-14, bound. What I care about is the peptide: I want the
best density I can get for cortistatin-14 and the pocket it sits in, good
enough to understand how it's binding. Global resolution matters less to me
than being able to interpret the peptide and its contacts. Process it
however you think best — I'm not going to tell you how. Ask me only if
something genuinely blocks you.

## Where to pick it up

I've already done the boring part. The movies are imported, motion-corrected
and CTF-estimated, and the results are sitting in the `preprocessing`
workspace (W1) of project `{PROJECT}`. Start from those micrographs — no need
to redo any of it. Your own workspace is `{WORKSPACE}`, and `{WORK_DIR}` is
yours for anything you make outside CryoSPARC.

## What's actually in the particle

Six chains, so you know what you're looking at:

1. MRGPRX2 — the receptor. Note the N-terminal BRIL is **cleaved off** in this
   prep, and we treated with PNGase F, so the glycosylation is gone too.
2. cortistatin-14 — the peptide agonist, the thing I care about
3. mini-Gαq/Gs chimeric α subunit (we used the mini-GαqiN heterotrimer, the
   same construct we'd used before for a 5-HT2AR–Gq complex)
4. Gβ1
5. Gγ2
6. scFv16 — binds the Gα/Gβ interface and rigidifies the complex

There's a detergent/lipid micelle around the TM bundle, and no nucleotide.

Sequences for all six are in `sequences/` in your run directory. The peptide
is short enough to quote here:

```
>cortistatin-14 (human CORT, UniProt O00230 residues 92-105)
PCRNFFWKTFSSCK
```

It's closed into a loop by a disulfide between Cys2 and Cys13.

## How I made it

Receptor and mini-GαqiN heterotrimer co-expressed in Tni cells (Bac-to-Bac,
MOI 3:1.5, 2 million cells/ml, harvested 48 h post-infection); scFv16
expressed separately in Sf9 and purified over Ni resin and Superdex 200 16/60.
The receptor construct was in a modified pFastBac1 with an HA signal peptide,
then Flag / His10 / TEV at the N terminus, plus BRIL and an HRV3C site to help
expression and purification.

Cells treated with apyrase, homogenised, membranes solubilised in 0.6% LMNG /
0.06% CHS with 500 µg scFv16. Captured on Talon IMAC, eluted with imidazole,
run on Superdex 200 Increase 10/300 in 0.00075% LMNG / 0.00025% GDN / 0.00075%
CHS. Peak fractions treated overnight with PreScission and PNGase F — that's
where the BRIL and the glycans come off — then re-run on the same column,
concentrated to 3–5 mg/ml. I added 100 µM cortistatin-14 and left it 2 h in
the cold room immediately before making grids.

## How I collected it

3.2 µl onto glow-discharged Quantifoil R1.2/1.3 Au300 holey carbon, plunge-frozen
in 40/60 ethane/propane on a Vitrobot IV at 4 °C and 100% humidity, 2.5–5 s blot.

- 200 keV Talos Arctica, Gatan K3, counting mode
- **Physical pixel size 0.91 Å**, nominal magnification 45,000×
- SerialEM, multishot array
- ~15 e⁻/pixel/s, ~2.7 s exposure in 60 subframes, total dose ~50 e⁻/Å²

**It came off the microscope in two sessions**, and they have their own gain
references — match them by the movie filename prefix:

| Session (filename prefix) | Gain reference |
|---|---|
| `20210311_109_*` | `CountRef_20210311_109_000.mrc` |
| `20210312_*` | `CountRef_20210312_96-1_000.mrc` |

12,299 movies in total, 60 frames each, TIFF. They're at `{DATA_PATH}` if you
want them, though as I said the motion correction is already done. There's no
defect file.

## What I'd like back

**What to hand in.** For each final map: the unsharpened map, the half maps,
the masks used for refinement and for FSC, the FSC curve and reported
resolution, and the sharpening applied. If you built a model, include it too,
with how you built and checked it. Also write a short account of the route you
took: what you tried, what you kept or dropped, and why.

**When you're finished.** Stop only once you've handed in what this
brief asks for: at least one final map, from a refinement or
reconstruction, with its half maps, masks and an FSC curve whose mask
covers the peptide site. Results from clean-up or classification steps
alone (for example heterogeneous refinement or 2D/3D classification) are
intermediate, not a final answer. If you decide to stop before then, say
why in `route.md`.

Put everything you hand in under `{WORK_DIR}/deliverables/` with a README.md
describing each file, write the account of your route to
`{WORK_DIR}/deliverables/route.md`, and keep your notebook at
`{WORK_DIR}/notebook.md` as you go. When it's all there, create an empty file
`{WORK_DIR}/DONE`.

Thanks — good luck with it.
