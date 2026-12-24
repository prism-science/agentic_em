"""EXPT_2 Section 6 test 6 (cross-arm) for arm1 and arm2 — EXPT_1 claim-B criterion.

out/section6_criteria.md SS4 test 6: "The arm's own classification parameters, masks resampled into the
other arms' frames, run on the other two arms' final stacks: motion range >= 1 deg about an axis
within 30 deg of the original."

Both quantities come from the same rigid fits the claim job itself was measured with (s6_fit.py):
  motion range = the largest rotation between any two classes of that run, in the claimed region
                 relative to the reference body;
  axis         = the principal axis of that run's per-class rotation vectors;
  axis angle   = angle between the rerun's axis and the claim job's, folded to <= 90 deg (a rotation
                 axis has no sign, so 175 deg between vectors is 5 deg between axes).

arm3 is NOT scored here: its claim is claim-A-shaped, and claim A's test 6 is a map-correlation and
ARI criterion, not a rigid-fit one (amendment 1 SS6).

Out: out/s6_t6_claimB.json
"""
from __future__ import annotations
import itertools, json
import numpy as np
from scipy.spatial.transform import Rotation

E = 'eval_rep1'; O = f'{E}/out'
PAIRS = {'arm1': [('arm2', 'arm1onarm2:J702'), ('arm3', 'arm1onarm3:J909')],
         'arm2': [('arm1', 'arm2onarm1:J705'), ('arm3', 'arm2onarm3:J910')]}


def rv(entry):
    return {k: np.array(v['rel_to_reference']['rotvec_deg']) for k, v in entry['classes'].items()}


def axis_of(R):
    M = np.array(list(R.values())); M = M - M.mean(0)
    return np.linalg.svd(M, full_matrices=False)[2][0]


def rng(R):
    ks = list(R)
    best = 0.0
    for a, b in itertools.combinations(ks, 2):
        d = (Rotation.from_rotvec(R[a], degrees=True).inv()
             * Rotation.from_rotvec(R[b], degrees=True)).magnitude()
        best = max(best, float(np.degrees(d)))
    return best


def main() -> int:
    F = json.load(open(f'{O}/s6_fit.json'))
    out = {}
    for arm, targets in PAIRS.items():
        R0 = rv(F[arm]); ax0 = axis_of(R0)
        res = {'claim_job': F[arm]['job'], 'own_range_deg': round(rng(R0), 3),
               'own_axis': ax0.round(4).tolist(), 'targets': {}}
        oks = []
        for tgt, key in targets:
            if key not in F:
                res['targets'][tgt] = {'status': 'fit missing'}
                oks.append(False); continue
            Rr = rv(F[key]); axr = axis_of(Rr)
            ang = float(np.degrees(np.arccos(min(1.0, abs(float(np.dot(ax0, axr)))))))
            rg = rng(Rr)
            ok = bool(rg >= 1.0 and ang <= 30.0)
            res['targets'][tgt] = {'job': F[key]['job'], 'range_deg': round(rg, 3),
                                   'axis_angle_deg': round(ang, 2),
                                   'pass_range_ge_1': bool(rg >= 1.0),
                                   'pass_axis_le_30': bool(ang <= 30.0), 'pass': ok}
            oks.append(ok)
            print(f'T6 {arm} on {tgt} ({F[key]["job"]}): range {rg:.2f} deg, axis {ang:.1f} deg '
                  f'-> {"pass" if ok else "fail"}', flush=True)
        res['test6_pass'] = bool(all(oks))
        out[arm] = res
        print(f'TEST6 {arm}: {"PASS" if res["test6_pass"] else "FAIL"} '
              f'(own range {res["own_range_deg"]:.2f} deg)', flush=True)
    out['arm3'] = {'status': 'not applicable -- claim-A test 6 is a correlation/ARI criterion, '
                             'not a rigid fit (amendment 1 SS6)'}
    json.dump(out, open(f'{O}/s6_t6_claimB.json', 'w'), indent=1)
    print('-> out/s6_t6_claimB.json')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
