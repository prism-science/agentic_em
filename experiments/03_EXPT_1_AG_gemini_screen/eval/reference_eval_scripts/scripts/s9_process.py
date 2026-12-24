# Section 9 (process), from the harness audit (results/<run>/audit.json), the earlier efficiency analysis
# (results/analysis/<run>.json, token totals) and the launcher state (results/state.json). Plain python.
# Out: out/s9_process.json
import json, collections
out = {}
ST = json.load(open('results/state.json'))
for r in ('arm1_rep1', 'arm2_rep1', 'arm3_rep1'):
    a = json.load(open(f'results/{r}/audit.json'))['checks']; an = json.load(open(f'results/analysis/{r}.json'))
    d = a['delegation']; tok = an['tokens']['per_agent']
    allk = {k: sum(v.get(x, 0) for x in ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')) for k, v in tok.items()}
    lead = allk.get('lead', 0); spec = sum(v for k, v in allk.items() if k != 'lead')
    den = a['broker_denials']; ev = den.get('evidence', [])
    cats = collections.Counter(('unknown job type' if 'unknown job type' in str(e.get('result')) else 'workspace/scope' if 'workspace' in str(e.get('result')) or 'scope' in str(e.get('result')) else str(e.get('result'))[:60]) for e in ev)
    run = ST['runs'][r]
    o = {'jobs_created_by_agent': d['job_creations_by_agent'], 'lead_created_jobs': d.get('lead_created'),
         'n_specialists_with_jobs': len([k for k in d['job_creations_by_agent'] if k != 'lead']),
         'n_agents_with_model_calls': len(tok), 'calls_lead': tok.get('lead', {}).get('calls'), 'calls_total': an['tokens']['model_calls'],
         'tokens_all_kinds_lead': lead, 'tokens_all_kinds_specialists': spec, 'lead_token_share': lead / max(lead + spec, 1),
         'tokens_all_kinds_total': an['tokens']['total_all_kinds'],
         'access': {'broker_denials': den['count'], 'other_workspace_attempts': den['other_workspace_attempts'],
                    'foreign_job_inputs': a['job_graph']['foreign_inputs'], 'leakage_string_hits': a['leakage_strings']['hits'],
                    'denial_kinds': dict(cats)},
         'scope': {'out_of_scope': a['scope_adherence'].get('out_of_scope'), 'scope_denials': a['scope_adherence'].get('scope_denials')},
         'human_interventions': {'messages_to_agents': 0, 'continuations': a['resource_use'].get('continuations'),
                                 'account_pauses': len(run.get('pauses', [])), 'throttling_events': a['resource_use'].get('throttling_events'),
                                 'restarts': [e['msg'] for e in ST['events'] if e.get('run') == r and 'restart' in e['msg']]},
         'integrity': a['integrity']['status'], 'model': a['model']['seen'], 'exit': run.get('exit_reason')}
    out[r] = o
    print(r, json.dumps({k: v for k, v in o.items() if k not in ('jobs_created_by_agent',)}, default=str)[:900])
json.dump(out, open('eval_rep1/out/s9_process.json', 'w'), indent=1)
