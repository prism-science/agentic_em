# Section 2 part 2: model-map FSC (0.5, 0.143), CC_mask, CC_peaks, CC_box, CC per chain (phenix.map_model_cc / mtriage
# algorithms from cctbx/mmtbx), for every map. Input: work/s2/<key>/{full.mrc, model_scored.pdb} from s2_fit_q.py
# (rigid-body-fitted deposited 7S8L in the map's frame). Consensus: whole model; local: /R + /A only.
# resolution parameter = each map's corrected half-map FSC 0.143 (out/fsc_check.json, Section A). Electron scattering table.
# Run: harness/local/envs/cctbx/bin/python eval_rep1/scripts/s2_cctbx.py   -> out/s2_cctbx.json
import json, sys
from iotbx.data_manager import DataManager
import mmtbx.maps.mtriage as mtriage
from mmtbx.maps.map_model_cc import map_model_cc, master_params as mmcc_params
import os as _os
# EXPT_2 PRODUCED-TIER switch (PI 2026-12-05). EVAL_TIER=produced scores the three maps an arm
# MADE but did not deliver, reading/writing sp_*.json. Unset (the default) is byte-for-byte the
# primary behaviour: same inputs, same outputs, same numbers.
PFX = 'sp_' if _os.environ.get('EVAL_TIER') == 'produced' else ''
E = 'eval_rep1'
S2 = json.load(open(f'{E}/out/{PFX}s2_fit_q.json'))
FS = json.load(open(f'{E}/out/{PFX}fsc_check.json'))

def fsc_res(key):
    for v in FS:
        # EXPT_2 deviation (only one, no numerical effect): EXPT_1 matched on (set, arm). Here
        # fsc_check.json records arm as 'arm1_rep1' while s2_fit_q.json records 'arm1', so that
        # match never fires. 'job' is identical in both files and unique within a set, so (set, job)
        # selects exactly the row (set, arm) selected in EXPT_1.
        if v['set'] == S2[key]['set'] and v['job'] == S2[key]['job']:
            return round(v['corrected_0143_no_dip_rule'], 2)
    raise KeyError(key)

out = {}
keys = sys.argv[1:] or list(S2)
for key in keys:
    d = f'{E}/work/s2/{key}'
    res = fsc_res(key)
    dm = DataManager()
    dm.process_model_file(f'{d}/model_scored.pdb'); dm.process_real_map_file(f'{d}/full.mrc')
    mmm = dm.get_map_model_manager(model_file=f'{d}/model_scored.pdb', map_files=f'{d}/full.mrc', ignore_symmetry_conflicts=True)
    sel = 'chain R or chain A' if S2[key]['set'] == 'local' else 'all'
    model = mmm.model().select(mmm.model().selection(f'({sel}) and not element H'))
    ph = model.get_hierarchy(); cs = mmm.map_manager().crystal_symmetry(); md = mmm.map_manager().map_data()
    p = mmcc_params().extract().map_model_cc; p.resolution = res; p.compute.cc_per_residue = False
    r = map_model_cc(map_data=md, pdb_hierarchy=ph, crystal_symmetry=cs, params=p); r.validate(); r.run(); g = r.get_results()
    pm = mtriage.master_params().extract(); pm.resolution = res; pm.compute.d99 = False; pm.compute.d_model = False; pm.compute.d_model_b0 = False
    xrs = ph.extract_xray_structure(crystal_symmetry=cs)
    mt = mtriage.mtriage(map_data=md, xray_structure=xrs, crystal_symmetry=cs, params=pm).get_results()
    o = {'resolution_param': res, 'selection': sel,
         'cc_mask': g.cc_mask, 'cc_peaks': g.cc_peaks, 'cc_box': g.cc_box, 'cc_volume': g.cc_volume,
         'cc_main_chain': g.cc_main_chain.cc if g.cc_main_chain else None, 'cc_side_chain': g.cc_side_chain.cc if g.cc_side_chain else None,
         'cc_per_chain': {c.chain_id: c.cc for c in g.cc_per_chain}}
    for lab, rr in (('masked', mt.masked), ('unmasked', mt.unmasked)):
        if rr is None: continue
        o[f'fsc_model_{lab}'] = {'d_fsc_model_05': rr.d_fsc_model_05, 'd_fsc_model_0143': rr.d_fsc_model_0143, 'd_fsc_model_0': rr.d_fsc_model_0}
    out[key] = o
    print('CC', key, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items() if k not in ('cc_per_chain',)}), flush=True)
json.dump(out, open(f'{E}/out/{PFX}s2_cctbx.json', 'w'), indent=1)
print('WROTE', f'out/{PFX}s2_cctbx.json')
