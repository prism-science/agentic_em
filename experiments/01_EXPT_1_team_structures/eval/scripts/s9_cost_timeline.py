# Cumulative model cost over each run (for the overall-performance figure). Approximation, stated in the figure legend:
# the run's API-equivalent total (Claude Code's own session totals, results/analysis/<run>.json) is apportioned over time by
# the token use of every model call (results/<run>/stream.jsonl; one record per call via analyze_runs.stream_calls,
# deduplicated by message id, all agents), each call weighted by relative token prices
# (cache read 0.1, input 1, cache write 2 (1-h cache), output 5). Output tokens in the stream are known to be undercounted;
# the scaling to the true total absorbs that, so only the timing of cost, not the total, is approximate.
# Time axis = hours from run start (results/state.json 'started'), the same clock as Section 8 / out/s8_route.json.
# Plain python (from harness/): local/envs/cctbx/bin/python eval_rep1/scripts/s9_cost_timeline.py -> eval_rep1/out/s9_cost_timeline.json
import json, sys, datetime as dt
sys.path.insert(0, '.')
import analyze_runs as AR
W = {'cache_read_input_tokens': 0.1, 'input_tokens': 1.0, 'cache_creation_input_tokens': 2.0, 'output_tokens': 5.0}
ST = json.load(open('results/state.json'))
def ts(x):
    if isinstance(x, dict): x = x['$date']
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00')).timestamp()
out = {}
for arm in ('arm1', 'arm2', 'arm3'):
    run = f'{arm}_rep1'; t0 = ts(ST['runs'][run]['started'])
    stream = (json.loads(l) for l in open(f'results/{run}/stream.jsonl') if l.strip().startswith('{'))
    calls = sorted((c for c in AR.stream_calls(stream) if c[0]), key=lambda c: c[0])
    total = json.load(open(f'results/analysis/{run}.json'))['tokens']['session_totals']['api_equiv_cost_usd']
    w = [sum(W[k] * u.get(k, 0) for k in W) for _, _, u in calls]; s = sum(w)
    cum, h, acc = [], [], 0.0
    for (tt, _, _), wi in zip(calls, w):
        acc += wi; h.append((tt.timestamp() - t0) / 3600); cum.append(total * acc / s)
    out[arm] = {'total_usd': total, 'n_calls': len(calls), 'h': [round(x, 4) for x in h], 'cum_usd': [round(x, 3) for x in cum]}
    print(arm, len(calls), 'calls; total $', total, '; cost at 10/20/30 h:',
          [round(next((c for x, c in zip(h, cum) if x >= T), cum[-1]), 1) for T in (10, 20, 30)])
json.dump(out, open('eval_rep1/out/s9_cost_timeline.json', 'w'))
