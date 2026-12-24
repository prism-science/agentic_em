# Section 2: EMRinger (Barad et al. 2015; mmtbx.programs.emringer, = phenix.emringer) on every map's unfiltered full map
# with the rigid-body-fitted deposited 7S8L. Consensus: whole model; local: /R + /A only.
# Run: harness/local/envs/cctbx/bin/python eval_rep1/scripts/s2_emringer.py  -> out/s2_emringer.json
import os as _os
# EXPT_2 PRODUCED-TIER switch (PI 2026-12-05). EVAL_TIER=produced scores the three maps an arm
# MADE but did not deliver, reading/writing sp_*.json. Unset (the default) is byte-for-byte the
# primary behaviour: same inputs, same outputs, same numbers.
PFX = 'sp_' if _os.environ.get('EVAL_TIER') == 'produced' else ''
import json, os, sys, io, contextlib, gemmi
from iotbx.cli_parser import run_program
from mmtbx.programs import emringer
E = 'eval_rep1'; S2 = json.load(open(f'{E}/out/{PFX}s2_fit_q.json')); out = {}
for key, v in S2.items():
    d = f'{E}/work/s2/{key}'
    st = gemmi.read_structure(f'{d}/model_scored.pdb'); st.remove_hydrogens()
    if v['set'] == 'local':
        for m in st:
            for ch in [c.name for c in m if c.name not in ('R', 'A')]: m.remove_chain(ch)
    st.setup_entities(); st.write_pdb(f'{d}/model_emr.pdb')
    cwd = os.getcwd(); os.chdir(d)
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            r = run_program(program_class=emringer.Program, args=['model_emr.pdb', 'full.mrc', 'output_base=emringer'], logger=sys.stdout)
    finally:
        os.chdir(cwd)
    open(f'{d}/emringer.log', 'w').write(log.getvalue())
    sc = [l for l in log.getvalue().splitlines() if 'EMRinger Score' in l or 'Optimal Threshold' in l or 'Rotamer-Ratio' in l]
    out[key] = {'lines': sc}
    print('EMR', key, ' | '.join(sc), flush=True)
json.dump(out, open(f'{E}/out/{PFX}s2_emringer.json', 'w'), indent=1)
