# Source documents

The original publication of these data is given **verbatim** to every agent in
every arm, as text extracted from the PDF. The PDF itself is also copied into
each run so that agents can look at figures, such as the Extended Data
processing flow charts.

1. Put the PDFs named in `sources.yaml` in this directory:
   - `Cao2021_Nature.pdf` (required): the full article from Nature,
     doi:10.1038/s41586-021-04126-6, including Methods and Extended Data.
   - `Cao2021_Nature_SI.pdf` (optional): the Supplementary Information.
2. Run `python prepare_sources.py`. It extracts text with `pdftotext`, writes
   `<id>.txt` next to each PDF, and records hashes in `manifest.json`.
3. Check the extracted text: reading order across the two columns, and figure
   legends. Fix only extraction artefacts, never content. Then re-run with
   `--keep-text` so your corrections are hashed rather than overwritten.

The article is not under an open licence. The copy here was supplied by the PI
for this experiment; don't distribute the package outside the collaboration.

## Status of the supplied copy

`Cao2021_Nature.pdf` (23 pages: main text, Methods, Extended Data, Reporting
Summary) was supplied by the PI and extracted with `pdftotext`. The reading
order of the two-column text was checked in the Methods. Two images that carry
data, rather than only pictures, were transcribed into the text at the point
where they appear, each clearly labelled as a transcription:

- Extended Data Table 1 (page 20): cryo-EM data collection, refinement and
  validation statistics for all five complexes.
- Extended Data Fig. 3c, d (page 13): the processing flow charts for the two
  cortistatin-14 complexes.

The paper is internally inconsistent in two places, and both values are kept
as printed: final particles for MRGPRX2–Gq–cortistatin-14 are 2,020,927 in the
flow chart but 2,029,927 in the table; initial particles for
MRGPRX2–Gi1–cortistatin-14 are 3,773k in the chart but 3,733,419 in the table.
The other Extended Data figures are images only. Their legends are in the
text, and agents can view the figures in the PDF.
