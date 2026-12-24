"""Which RUN supplies each arm's results, and that run's hand-in job, local job, and CryoSPARC workspace.

All three EXPT_1_AG replicate-1 arms completed cleanly with full scope enforcement active (arm3 live
bound 24 job experts with 1 live scope denial and 0 out-of-scope calls; all audit.py checks PASS).

Usage (from EXPT_1_AG/):
    exec(open('eval_rep1/scripts/runs.py').read())
"""
from pathlib import Path

PROJECT = 'P4'
RESULTS_DIR = Path('harness/results')

ARM_RUN = {
    'arm1': 'arm1_rep1',
    'arm2': 'arm2_rep1',
    'arm3': 'arm3_rep1',
}

RUN_INFO = {
    'arm1_rep1': {'handin': 'J899', 'local': 'J924', 'ws': 'W18'},
    'arm2_rep1': {'handin': 'J1034', 'local': 'J1038', 'ws': 'W20'},
    'arm3_rep1': {'handin': 'J1039', 'local': 'J1047', 'ws': 'W19'},
}

ARMS = [ARM_RUN[a] for a in ('arm1', 'arm2', 'arm3')]
HANDIN = {r: RUN_INFO[r]['handin'] for r in ARMS}
LOCAL_JOB = {r: RUN_INFO[r]['local'] for r in ARMS}
WS = {r: RUN_INFO[r]['ws'] for r in ARMS}
RUN_OF = {a: r for a, r in ARM_RUN.items()}
