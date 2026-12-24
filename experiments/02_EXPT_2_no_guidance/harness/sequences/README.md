# sequences/ — FASTA files for all six chains

These are copied verbatim into every run directory as `sequences/`. The processing
agents have **no network**, so a missing FASTA cannot be recovered at run time:
`render_runs.py` refuses to render if any file in the "required" table below is
absent or empty.

## Supplied (written by the setup agent)

| File | Chain | Notes |
|---|---|---|
| `cortistatin14.fasta` | cortistatin-14, the peptide agonist | 14 residues, `PCRNFFWKTFSSCK`. Intramolecular disulfide Cys2–Cys13. Taken from the PI's handover text. |

## Required from the PI — **not yet supplied**

Please add these five files to this directory. Plain FASTA, one record per file,
single-letter amino-acid codes. The exact construct matters more than the
database entry: give the sequence **as expressed**, including tags that are still
present in the particle and excluding anything cleaved off during purification.

| File | Chain | What exactly |
|---|---|---|
| `mrgprx2.fasta` | receptor | **Mature construct sequence as expressed.** Per the handover, the N-terminal BRIL and the HA/Flag/His10/TEV region are cleaved by PreScission before grid making, and PNGase F removes glycosylation — so this should be the sequence that is actually in the particle, not the full pFastBac1 insert. If any tag residues survive the cleavage, include them. |
| `mini_gaq_chimera.fasta` | mini-Gαq/Gs chimeric α subunit | The mini-GαqiN construct as used (Gs/mini-Gq chimera), not wild-type GNAQ. |
| `gbeta1.fasta` | Gβ1 | |
| `ggamma2.fasta` | Gγ2 | |
| `scfv16.fasta` | scFv16 | Single-chain Fv; include the linker as expressed. |

### Why "as expressed" matters here

The agents are told what is in the particle and nothing about how the data were
processed. If a sequence carries a tag that was actually cleaved, or omits one
that was not, any model building or density interpretation they attempt at the
end will be wrong in a way they cannot diagnose — they have no publication and no
reference model to check against.

### Checking your files

After adding them:

```
python3 render_runs.py --dry-run
```

It validates, for every file in both tables, that the file exists, parses as
FASTA, contains exactly one record, and holds only valid amino-acid letters.
It names any file that fails and exits non-zero.
