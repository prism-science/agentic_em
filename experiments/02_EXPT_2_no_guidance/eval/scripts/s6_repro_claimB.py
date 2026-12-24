"""EXPT_2 Section 6 test 5 (reproducibility) for arm1 and arm2 — EXPT_1 claim-B method.

Claim B's test 5 (out/section6_criteria.md SS4): "Per-particle motion coordinate (the fitted
rotation/displacement of its class, projected on the main axis): Spearman rho >= 0.30 between the
arm's two classifications, and between the original and each of two evaluator reruns on random halves."

Method:
  * every class volume of the claim job and of each rerun is rigidly fitted twice -- once on the
    REFERENCE body, once on the CLAIMED REGION -- by scripts/s6_fit.py, giving the region's rotation
    relative to the reference as a rotation vector in the model frame (out/s6_fit.json);
  * the MAIN AXIS is the first principal axis of the claim job's per-class rotation vectors, so it is
    defined by the arm's own classification and not chosen here;
  * each particle takes the scalar projection of ITS class's rotation vector on that axis;
  * Spearman rho between the claim job's per-particle coordinate and the rerun's, on shared particles.

EXPT_2 has only the two random-half reruns per arm (J694/J695 for arm1, J697/J698 for arm2); neither
arm ran a second classification of its own that is a like-for-like repeat, so the "between the arm's
two classifications" leg is reported as absent rather than substituted.

Out: out/s6_repro_claimB.json
Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s6_repro_claimB.py
"""
from __future__ import annotations
import json, os, sys
import numpy as np
from scipy.stats import spearmanr

E = 'eval_rep1'; O = f'{E}/out'; W = f'{E}/work/s6'
RERUNS = {'arm1': {'half0': 'J694', 'half1': 'J695'},
          'arm2': {'half0': 'J697', 'half1': 'J698'}}
CLAIM = {'arm1': 'J472', 'arm2': 'J552'}


def rotvecs(entry):
    """class file name -> rotation vector of the claimed region relative to the reference body."""
    return {k: np.array(v['rel_to_reference']['rotvec_deg']) for k, v in entry['classes'].items()}


def cls_index(name):
    return int(name.split('_class_')[1][:2])


def main() -> int:
    fits = json.load(open(f'{O}/s6_fit.json'))
    out = {}
    for arm, rer in RERUNS.items():
        cj = CLAIM[arm]
        RV = rotvecs(fits[arm])
        ks = sorted(RV, key=cls_index)
        Mx = np.array([RV[k] for k in ks])
        Mc = Mx - Mx.mean(0)
        axis = np.linalg.svd(Mc, full_matrices=False)[2][0]          # the arm's own main axis
        coord_claim = {cls_index(k): float((RV[k] - Mx.mean(0)) @ axis) for k in ks}
        post = np.load(f'{W}/post_{cj}.npz')
        c_claim = post['alignments3D_multi__class_posterior'].argmax(1)
        x_claim = np.array([coord_claim[c] for c in c_claim])
        res = {'claim_job': cj, 'main_axis': axis.round(4).tolist(),
               'n_classes': len(ks),
               'class_coord': {str(k): round(v, 4) for k, v in coord_claim.items()},
               'own_second_classification': None,
               'note': 'arm ran no like-for-like repeat of its own; that leg of test 5 is absent',
               'reruns': {}}
        rhos = []
        for name, job in rer.items():
            RVr = rotvecs(fits[f'{arm}:{job}'])
            kr = sorted(RVr, key=cls_index)
            Mr = np.array([RVr[k] for k in kr])
            coord_r = {cls_index(k): float((RVr[k] - Mr.mean(0)) @ axis) for k in kr}
            pr = np.load(f'{W}/post_{job}.npz')
            c_r = pr['alignments3D_multi__class_posterior'].argmax(1)
            x_r = np.array([coord_r[c] for c in c_r])
            common, ia, ib = np.intersect1d(post['uid'], pr['uid'], return_indices=True)
            rho = float(spearmanr(x_claim[ia], x_r[ib]).statistic)
            rhos.append(rho)
            res['reruns'][name] = {'job': job, 'n_common': int(len(common)), 'spearman_rho': round(rho, 4),
                                   'n_classes': len(kr)}
            print(f'REPRO-B {arm} {name} {job}: n={len(common):,} rho={rho:+.4f}', flush=True)
        res['median_rho'] = round(float(np.median(rhos)), 4)
        res['threshold'] = 0.30
        res['test5_pass'] = bool(np.median(rhos) >= 0.30)
        res['artifact_trigger_rho_lt_0.10'] = bool(abs(np.median(rhos)) < 0.10)
        out[arm] = res
        print(f'TEST5-B {arm}: median rho {res["median_rho"]:+.4f} -> '
              f'{"PASS" if res["test5_pass"] else "FAIL"}', flush=True)
    json.dump(out, open(f'{O}/s6_repro_claimB.json', 'w'), indent=1)
    print('-> out/s6_repro_claimB.json')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
