# EXPT_2 port of EXPT_1 s5_wrap.py. ONE substitution: the cctbx resolution-lookup line it patches, because
# EXPT_2's s2_cctbx.py matches on (set, job) rather than (set, arm) -- fsc_check.json records the arm as
# 'arm1_rep1' here while s2_fit_q.json records 'arm1', so EXPT_1's (set, arm) match never fires. Same row
# selected either way. Everything else, including the 5 KEYS scored, is EXPT_1's text unchanged.
# Section 5: rerun sections 2 and 1b on the equal-N (and whole-stack) fixed-protocol maps with the UNCHANGED scripts.
# The script text is executed with only its inputs/outputs redirected (so earlier results are never overwritten):
#   map list  -> MAPS_S5 below (consensus set, pose = out/s5_poses.json from s5_fsc.py)
#   outputs   -> out/s5_*.json, work/s5/<key>/, viz/maps/locres_s5_<key>.mrc ; no scores_long writes (s5_rows.py does that)
#   resolution parameter for cctbx -> out/s5_fsc.json (corrected FSC 0.143, same definition as Section A)
# Note: pep_inside_equal_volume in s5_fit_q.json is measured on the ORIGINAL figure map (no figure maps were made for these
# maps) and must be ignored. Usage:
#   chimerax --nogui --offscreen --exit --script "eval_rep1/scripts/s5_wrap.py fit_q"     (then: locres)
#   harness/local/envs/cctbx/bin/python eval_rep1/scripts/s5_wrap.py cctbx                 (then: emringer)
import json, sys
E = 'eval_rep1'; O = f'{E}/out'
WHICH = sys.argv[1] if len(sys.argv) > 1 else 'fit_q'
KEYS = ['arm1_p100', 'arm2_eqN', 'arm3_eqN', 'arm2_p100', 'arm3_p100']
FIG = {'arm1': 'fig_arm1', 'arm2': 'fig_arm2', 'arm3': 'fig_arm3'}
PS = json.load(open(f'{O}/s5_poses.json'))
JOBS = json.load(open(f'{O}/s5_jobs.json'))['jobs']
MAPS_S5 = [(f's5_{k}', 'consensus', k.split('_')[0], f"{JOBS[k + '_nu']['uid']} fixed-protocol {k}", PS[k]['h1'], PS[k]['h2'],
            PS[k]['flip'], PS[k]['model_pos'], FIG[k.split('_')[0]]) for k in KEYS if k in PS]
ML = "exec(open('eval_rep1/scripts/maplist.py').read())"
OVR = ML + "; MAPS = MAPS_S5"
def patched(path, subs):
    s = open(path).read()
    for a, b in subs:
        assert a in s, (path, a); s = s.replace(a, b)
    return s
sys.argv = [sys.argv[0]]
if WHICH == 'fit_q':
    exec(patched(f'{E}/scripts/s2_fit_q.py', [(ML, OVR), ("{E}/work/s2/{key}", "{E}/work/s5/{key}"), ("s2_fit_q.json", "s5_fit_q.json")]))
elif WHICH == 'locres':
    MLf = "exec(open(f'{E}/scripts/maplist.py').read())"
    exec(patched(f'{E}/scripts/s1b_locres.py', [(MLf, MLf + "; MAPS = MAPS_S5"),("s2_fit_q.json", "s5_fit_q.json"),
                                                 ("s1b_locres_{", "s5_locres_{")]))
elif WHICH == 'cctbx':
    src = patched(f'{E}/scripts/s2_cctbx.py', [("s2_fit_q.json", "s5_fit_q.json"), ("{E}/work/s2/{key}", "{E}/work/s5/{key}"),
                                                ("fsc_check.json", "s5_fsc.json"), ("s2_cctbx.json", "s5_cctbx.json"),
                                                ("if v['set'] == S2[key]['set'] and v['job'] == S2[key]['job']:", "if 's5_' + v['job'] == key:")])
    exec(src)
elif WHICH == 'emringer':
    exec(patched(f'{E}/scripts/s2_emringer.py', [("s2_fit_q.json", "s5_fit_q.json"), ("s2_emringer.json", "s5_emringer.json"), ("work/s2/", "work/s5/")]))
