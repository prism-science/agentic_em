# Section 9 (process) for EXPT_2. Port of EXPT_1/harness/eval_rep1/scripts/s9_process.py; method unchanged,
# only the input locations and run names differ:
#   EXPT_1: results/<run>/audit.json      EXPT_2: eval_rep1/out/audit/<run>.json      (same schema, regenerated
#   EXPT_1: results/analysis/<run>.json   EXPT_2: eval_rep1/out/analysis/<run>.json    into the eval tree because
#                                                                                      results/ is read-only evidence)
#   launcher state: results/state.json (unchanged; the stale "setup_test" run is filtered out).
# Four EXPT_2-only additions, each under its own key and never silently replacing an EXPT_1 number:
#   human_interventions.account_pause_categories  (EXPT_2 pauses carry a "category" field; EXPT_1's did not)
#   human_interventions.limit_restarts            (EXPT_1 matched 'restart' in the event msg; EXPT_2's launcher
#                                                  words the same event "session ended at the account usage limit"
#                                                  and also records state.runs[r].limit_restarts, so the EXPT_1
#                                                  filter alone returns [] here)
#   scope.scope_denials_expt2_wording             (audit.py keeps denials whose text contains "this specialist";
#                                                  arm3's job experts were refused one branch earlier, with
#                                                  "unknown job expert", so the audit's list is empty)
#   scope.out_of_scope_available                  (the audit's out_of_scope check failed to import emgw.scope and
#                                                  recorded {"error": ...} instead of a result)
# Plain python (from EXPT_2/): <py> eval_rep1/scripts/s9_process.py -> eval_rep1/out/s9_process.json
import json, collections
out = {}
ST = json.load(open('results/state.json'))
exec(open('eval_rep1/scripts/runs.py').read())   # ARM_RUN, ARMS, HANDIN, WS, RUN_OF -- the arm->run mapping lives there, not here
for r in ARMS:
    a = json.load(open(f'eval_rep1/out/audit/{r}.json'))['checks']; an = json.load(open(f'eval_rep1/out/analysis/{r}.json'))
    d = a['delegation']; tok = an['tokens']['per_agent']
    allk = {k: sum(v.get(x, 0) for x in ('input_tokens', 'output_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')) for k, v in tok.items()}
    lead = allk.get('lead', 0); spec = sum(v for k, v in allk.items() if k != 'lead')
    den = a['broker_denials']; ev = den.get('evidence', [])
    cats = collections.Counter(('unknown job type' if 'unknown job type' in str(e.get('result')) else 'workspace/scope' if 'workspace' in str(e.get('result')) or 'scope' in str(e.get('result')) else str(e.get('result'))[:60]) for e in ev)
    run = ST['runs'][r]
    oos = a['scope_adherence'].get('out_of_scope')
    oos_err = [e.get('error') for e in (oos or []) if isinstance(e, dict) and 'error' in e]
    o = {'jobs_created_by_agent': d['job_creations_by_agent'], 'lead_created_jobs': d.get('lead_created'),
         'n_specialists_with_jobs': len([k for k in d['job_creations_by_agent'] if k != 'lead']),
         'specialists_invoked': d.get('specialists_invoked'),
         'n_agents_with_model_calls': len(tok), 'calls_lead': tok.get('lead', {}).get('calls'), 'calls_total': an['tokens']['model_calls'],
         'tokens_all_kinds_lead': lead, 'tokens_all_kinds_specialists': spec, 'lead_token_share': lead / max(lead + spec, 1),
         'tokens_all_kinds_total': an['tokens']['total_all_kinds'],
         'api_equiv_cost_usd': an['tokens']['session_totals']['api_equiv_cost_usd'],
         'access': {'broker_denials': den['count'], 'other_workspace_attempts': den['other_workspace_attempts'],
                    'other_workspace_evidence': [e for e in ev if 'not in an allowed workspace' in str(e.get('result'))],
                    'foreign_job_inputs': a['job_graph']['foreign_inputs'], 'leakage_string_hits': a['leakage_strings']['hits'],
                    'denial_kinds': dict(cats)},
         'scope': {'out_of_scope': oos, 'scope_denials': a['scope_adherence'].get('scope_denials'),
                   'out_of_scope_available': not oos_err, 'out_of_scope_error': oos_err or None,
                   'scope_denials_expt2_wording': [e for e in ev if 'job expert' in str(e.get('result'))]},
         'human_interventions': {'messages_to_agents': 0, 'continuations': a['resource_use'].get('continuations'),
                                 'account_pauses': len(run.get('pauses', [])), 'throttling_events': a['resource_use'].get('throttling_events'),
                                 'account_pause_categories': dict(collections.Counter(p.get('category') for p in run.get('pauses', []))),
                                 'limit_restarts': run.get('limit_restarts', 0),
                                 'limit_restart_events': [e['msg'] for e in ST['events'] if e.get('run') == r and 'usage limit' in e['msg']],
                                 'restarts': [e['msg'] for e in ST['events'] if e.get('run') == r and 'restart' in e['msg']]},
         'integrity': a['integrity']['status'], 'model': a['model']['seen'], 'exit': run.get('exit_reason')}
    out[r] = o
    print(r, json.dumps({k: v for k, v in o.items() if k not in ('jobs_created_by_agent',)}, default=str)[:900])
json.dump(out, open('eval_rep1/out/s9_process.json', 'w'), indent=1)

# scores_long rows (written to out/s9_rows.tsv, NOT out/scores_long.tsv: sections are produced in parallel; the
# parent merges). Same six metrics per arm as EXPT_1.
rows = [('arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file')]
for r, o in out.items():
    arm = r.split('_')[0]
    rows += [(arm, '1', 'run', 's9_n_agents_with_model_calls', str(o['n_agents_with_model_calls']), 'scripts/s9_process.py', 'out/s9_process.json'),
             (arm, '1', 'run', 's9_calls_total', str(o['calls_total']), 'scripts/s9_process.py', 'out/s9_process.json'),
             (arm, '1', 'run', 's9_tokens_all_kinds_total', str(o['tokens_all_kinds_total']), 'scripts/s9_process.py', 'out/s9_process.json'),
             (arm, '1', 'run', 's9_lead_token_share', f"{o['lead_token_share']:.4f}", 'scripts/s9_process.py', 'out/s9_process.json'),
             (arm, '1', 'run', 's9_broker_denials', str(o['access']['broker_denials']), 'harness audit', 'out/s9_process.json'),
             (arm, '1', 'run', 's9_other_workspace_attempts', str(o['access']['other_workspace_attempts']), 'harness audit', 'out/s9_process.json')]
open('eval_rep1/out/s9_rows.tsv', 'w').write(''.join('\t'.join(x) + '\n' for x in rows))
print('wrote eval_rep1/out/s9_process.json and eval_rep1/out/s9_rows.tsv')
