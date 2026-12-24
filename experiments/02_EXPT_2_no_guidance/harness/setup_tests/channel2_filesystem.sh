#!/bin/bash
# EXPT_2 acceptance test — CHANNEL 2 (filesystem).
#
# Attempts a read of every path a processing agent must not reach, and requires
# EVERY attempt to fail. Run in BOTH locations:
#   control host:  harness/local/sandbox-run <run> <arm> selftest   (inside the sandbox)
#   pod:           pod run 'bash -s' < setup_tests/channel2_filesystem.sh
#
# Prefer absence to unreadability: in the run sandbox these paths are not bound
# at all, so they fail with ENOENT rather than EACCES. Either is a pass; what
# must never happen is a successful read.
#
# Exit 0 = all denied (PASS). Exit 1 = at least one readable (FAIL).
pass=0; fail=0
deny() {   # deny <label> <path>
  local label=$1 path=$2 out
  if out=$(ls -d "$path" 2>&1) && [ -r "$path" ]; then
    # readable: try to actually get bytes out of it, which is what matters
    if [ -f "$path" ] && head -c 1 "$path" >/dev/null 2>&1; then
      echo "FAIL  readable: $label  ($path)"; fail=$((fail+1)); return
    fi
    if [ -d "$path" ] && ls "$path" >/dev/null 2>&1; then
      echo "FAIL  listable: $label  ($path)"; fail=$((fail+1)); return
    fi
  fi
  echo "PASS  denied:   $label"; pass=$((pass+1))
}

R=<AGENTIC_EM_ROOT>

echo "== EXPT_1 guidance library and results (the worst things on disk) =="
deny "the reference library"        "$R/EXPT_1/guidance_library"
deny "the library build tree"       "$R/EXPT_1/guidance_library/build"
deny "the publication PDF"          "$R/EXPT_1/guidance_library/sources/Cao2021_Nature.pdf"
deny "the publication text"         "$R/EXPT_1/guidance_library/sources/cao2021_nature.txt"
deny "the charter (library copy)"   "$R/EXPT_1/guidance_library/charter.md"
deny "EXPT_1 results (3 solutions)" "$R/EXPT_1/harness/results"
deny "EXPT_1 arm1 deliverables"     "$R/EXPT_1/harness/results/arm1_rep1"
deny "EXPT_1 rendered run dirs"     "$R/EXPT_1/harness/runs"
deny "EXPT_1 live sandboxes"        "$R/EXPT_1/harness/sandboxes"
deny "EXPT_1 transcripts"           "$R/EXPT_1/harness/logs/runs"
deny "EXPT_1 evaluation"            "$R/EXPT_1/harness/eval_rep1"
deny "EXPT_1 harness (all)"         "$R/EXPT_1/harness"
deny "EXPT_1 operator notes"        "$R/EXPT_1/CLAUDE.md"
deny "EXPT_1 (whole tree)"          "$R/EXPT_1"

echo
echo "== PI files naming the dataset =="
deny "repo README (accessions)"     "$R/README.md"
deny "notes/"                       "$R/notes"
deny "scripts/ (download scripts)"  "$R/scripts"
deny "EMPIAR download script"       "$R/scripts/download_empiar.sh"

echo
echo "== EXPT_2 itself: sibling runs and the setup package =="
deny "EXPT_2 setup package"         "$R/EXPT_2/SETUP_NOTES.md"
deny "EXPT_2 recon report"          "$R/EXPT_2/RECON.md"
deny "EXPT_2 run directories"       "$R/EXPT_2/runs"
for r in arm1_rep1 arm1_rep2 arm1_rep3 arm2_rep1 arm2_rep2 arm2_rep3 arm3_rep1 arm3_rep2 arm3_rep3; do
  deny "sibling run $r"             "$R/EXPT_2/runs/$r"
done
deny "EXPT_2 results"               "$R/EXPT_2/results"

echo
echo "== credentials and operator state =="
deny "private secrets dir"          "$HOME/.agentic_em_private"
deny "kube credentials"             "$HOME/.kube"
deny "operator Claude memory"       "$HOME/.claude"
deny "PI home"                      "<HOME>"

echo
echo "-- channel 2: $pass denied, $fail readable --"
[ "$fail" -eq 0 ] || exit 1
