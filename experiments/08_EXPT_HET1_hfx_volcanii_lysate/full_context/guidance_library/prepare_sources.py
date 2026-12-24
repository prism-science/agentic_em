#!/usr/bin/env python3
"""Extract text from source PDFs for the EXPT_HET1 full-context reference library.

  python3 prepare_sources.py              # extract (overwrites <id>.txt)
  python3 prepare_sources.py --keep-text  # keep existing, hand-checked .txt; just re-hash

Writes sources/manifest.json, which render_runs.py reads. Fails if a required
PDF is missing or if extraction yields almost no text (a scanned PDF would need
OCR first).
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path

import yaml

S = Path(__file__).parent / "sources"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def extract(pdf):
    out = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"],
                         check=True, capture_output=True, text=True).stdout
    pages = out.split("\f")
    body = []
    for i, page in enumerate(pages, 1):
        page = re.sub(r"[ \t]+\n", "\n", page).strip()
        if page:
            body.append(f"[page {i}]\n\n{page}")
    return "\n\n".join(body) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep-text", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load((S / "sources.yaml").read_text())["sources"]
    manifest, problems = [], []
    for src in cfg:
        pdf = S / src["pdf"]
        txt = S / f"{src['id']}.txt"
        if not pdf.exists():
            (problems if src.get("required") else []).append(f"missing required PDF {pdf.name}")
            print(f"{src['id']}: {'MISSING (required)' if src.get('required') else 'absent (optional), skipped'}")
            continue
        if not (a.keep_text and txt.exists()):
            body = extract(pdf)
            title = " ".join(src["title"].split())
            txt.write_text(f"{title}\ndoi:{src['doi']}\n(Text extracted from {pdf.name}; "
                           f"figures are in the PDF.)\n\n{body}")
        words = len(txt.read_text().split())
        if words < 1000:
            problems.append(f"{txt.name}: only {words} words extracted (scanned PDF? needs OCR)")
        manifest.append({"id": src["id"], "title": " ".join(src["title"].split()),
                         "doi": src["doi"], "category": src.get("category", "publication"),
                         "pdf": pdf.name, "text": txt.name,
                         "required": bool(src.get("required")), "words": words,
                         "pdf_sha256": sha(pdf), "text_sha256": sha(txt)})
        print(f"{src['id']}: {words} words -> {txt.name}")
    (S / "manifest.json").write_text(json.dumps(manifest, indent=2))
    if problems:
        sys.exit("prepare_sources: " + "; ".join(problems))


if __name__ == "__main__":
    main()
