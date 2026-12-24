"""Section 2: EMRinger on every map's unfiltered full map with rigid-fitted deposited 7S8L."""
import contextlib
import io
import json
import os
import sys
import gemmi
from iotbx.cli_parser import run_program
from mmtbx.programs import emringer

E = os.environ["EVAL_DIR"]
S2 = json.load(open(f'{E}/out/s2_fit_q.json'))
out_path = f'{E}/out/s2_emringer.json'
out = json.load(open(out_path)) if os.path.exists(out_path) else {}

for key, v in S2.items():
    if key in out:
        print(f"EMR SKIP {key} (cached)", flush=True)
        continue
    d = f'{E}/work/s2/{key}'
    st = gemmi.read_structure(f'{d}/model_scored.pdb')
    st.remove_hydrogens()
    if v['set'] == 'local':
        for m in st:
            for ch in [c.name for c in m if c.name not in ('R', 'A')]:
                m.remove_chain(ch)
    st.setup_entities()
    st.write_pdb(f'{d}/model_emr.pdb')
    cwd = os.getcwd()
    os.chdir(d)
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            run_program(program_class=emringer.Program, args=['model_emr.pdb', 'full.mrc', 'output_base=emringer'], logger=sys.stdout)
    finally:
        os.chdir(cwd)
    open(f'{d}/emringer.log', 'w').write(log.getvalue())
    sc = [l for l in log.getvalue().splitlines() if 'EMRinger Score' in l or 'Optimal Threshold' in l or 'Rotamer-Ratio' in l]
    out[key] = {'lines': sc}
    print(f"EMR {key:24s} {' | '.join(sc)}", flush=True)

json.dump(out, open(out_path, 'w'), indent=1)
print('WROTE', out_path)
