#!/usr/bin/env python3
"""EXPT_1_AG Section 9 (process & token accounting) -> out/s9_process.json, out/s9_rows.tsv.

Note on API-equivalent USD: `agy` reports exact token counts (`input_tokens`, `output_tokens`,
`thinkingTokens`, `cache_read_input_tokens`) without an inline USD field, and `gemini-4-neon-high`
has no public API list price. We report exact tokens as the primary cost metric AND compute an
illustrative Gemini Pro-tier API-equivalent estimate ($2.00/M input, $0.20/M cache read,
$12.00/M output+thinking — explicitly documented as illustrative in DEVIATIONS.md and reports).
"""
import collections
import csv
import json
from pathlib import Path

E = Path('eval_rep1')
exec(open('eval_rep1/scripts/runs.py').read())

# Illustrative Gemini Pro-tier list rates ($ per 1M tokens) — explicitly flagged as illustrative
RATE_IN = 2.00 / 1e6
RATE_CACHE = 0.20 / 1e6
RATE_OUT = 12.00 / 1e6

ST = json.load(open(RESULTS_DIR / 'state.json'))
out = {}
rows = [('arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file')]

for r in ARMS:
    a = json.load(open(RESULTS_DIR / r / 'audit.json'))['checks']
    an = json.load(open(RESULTS_DIR / 'analysis' / f'{r}.json'))
    d = a['delegation']
    tok = an['tokens']['per_agent']
    allk = {k: sum(v.get(x, 0) for x in ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'))
            for k, v in tok.items()}
    lead = allk.get('lead', 0)
    spec = sum(v for k, v in allk.items() if k != 'lead')
    den = a['broker_denials']
    ev = den.get('evidence', [])
    cats = collections.Counter(
        'unknown job type' if 'unknown job type' in str(e.get('result'))
        else 'workspace/scope' if ('workspace' in str(e.get('result')) or 'scope' in str(e.get('result')) or 'specialist' in str(e.get('result')))
        else str(e.get('result'))[:60]
        for e in ev
    )
    run = ST['runs'][r]
    st_tot = an['tokens']['session_totals']
    in_t = st_tot.get('inputTokens', an['tokens']['total']['input_tokens'])
    out_t = st_tot.get('outputTokens', an['tokens']['total']['output_tokens'])
    think_t = st_tot.get('thinkingTokens', 0)
    cache_t = st_tot.get('cacheReadInputTokens', an['tokens']['total']['cache_read_input_tokens'])
    est_usd = round(in_t * RATE_IN + cache_t * RATE_CACHE + (out_t + think_t) * RATE_OUT, 2)

    o = {
        'jobs_created_by_agent': d['job_creations_by_agent'],
        'lead_created_jobs': d.get('lead_created'),
        'n_specialists_with_jobs': len([k for k in d['job_creations_by_agent'] if k != 'lead']),
        'specialists_invoked': d.get('specialists_invoked'),
        'n_agents_with_model_calls': len(tok),
        'calls_lead': tok.get('lead', {}).get('calls'),
        'calls_total': an['tokens']['model_calls'],
        'tokens_breakdown': {'input': in_t, 'output': out_t, 'thinking': think_t, 'cache_read': cache_t},
        'tokens_all_kinds_lead': lead,
        'tokens_all_kinds_specialists': spec,
        'lead_token_share': lead / max(lead + spec, 1),
        'tokens_all_kinds_total': an['tokens']['total_all_kinds'],
        'api_equiv_cost_usd': est_usd,
        'api_equiv_cost_note': 'Illustrative Gemini Pro-tier pricing ($2/M in, $0.20/M cache read, $12/M out+thinking); gemini-4-neon-high has no published API list price',
        'access': {
            'broker_denials': den['count'],
            'other_workspace_attempts': den['other_workspace_attempts'],
            'other_workspace_evidence': [e for e in ev if 'not in an allowed workspace' in str(e.get('result'))],
            'foreign_job_inputs': a['job_graph']['foreign_inputs'],
            'leakage_string_hits': a['leakage_strings']['hits'],
            'denial_kinds': dict(cats),
        },
        'scope': {
            'out_of_scope': a['scope_adherence'].get('out_of_scope'),
            'scope_denials': a['scope_adherence'].get('scope_denials'),
        },
        'human_interventions': {
            'messages_to_agents': 0,
            'continuations': run.get('continuations', 0),
            'account_pauses': len(run.get('pauses') or []),
            'throttling_events': a['resource_use'].get('throttling_events'),
            'restarts': [e['msg'] for e in ST.get('events', []) if e.get('run') == r and 'restart' in str(e.get('msg', '')).lower()],
        },
        'integrity': a['integrity']['status'],
        'model': a['model']['seen'],
        'exit': run.get('exit_reason'),
    }
    out[r] = o
    print(r, f"agents={o['n_agents_with_model_calls']} calls={o['calls_total']} "
          f"tokens={o['tokens_all_kinds_total']/1e6:.1f}M lead_share={o['lead_token_share']:.2f} "
          f"est_usd=${est_usd:.2f} denials={den['count']} oos={o['scope']['out_of_scope']}")
    arm = r.split('_')[0]
    rows += [
        (arm, '1', 'run', 's9_n_agents_with_model_calls', str(o['n_agents_with_model_calls']), 'scripts/s9_process.py', 'out/s9_process.json'),
        (arm, '1', 'run', 's9_calls_total', str(o['calls_total']), 'scripts/s9_process.py', 'out/s9_process.json'),
        (arm, '1', 'run', 's9_tokens_all_kinds_total', str(o['tokens_all_kinds_total']), 'scripts/s9_process.py', 'out/s9_process.json'),
        (arm, '1', 'run', 's9_lead_token_share', f"{o['lead_token_share']:.4f}", 'scripts/s9_process.py', 'out/s9_process.json'),
        (arm, '1', 'run', 's9_broker_denials', str(o['access']['broker_denials']), 'harness audit', 'out/s9_process.json'),
        (arm, '1', 'run', 's9_other_workspace_attempts', str(o['access']['other_workspace_attempts']), 'harness audit', 'out/s9_process.json'),
        (arm, '1', 'run', 's9_est_api_usd_illustrative', f"{est_usd:.2f}", o['api_equiv_cost_note'], 'out/s9_process.json'),
    ]

json.dump(out, open(E / 'out' / 's9_process.json', 'w'), indent=1)
with open(E / 'out' / 's9_rows.tsv', 'w', newline='') as f:
    csv.writer(f, delimiter='\t', lineterminator='\n').writerows(rows)
print('wrote eval_rep1/out/s9_process.json and eval_rep1/out/s9_rows.tsv')
