#!/usr/bin/env python3
"""EXPT_1_AG cumulative token & illustrative USD cost timeline over each run -> out/s9_cost_timeline.json."""
import datetime as dt
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path('harness').resolve()))
import analyze_runs as AR

# Illustrative Gemini Pro-tier list rates ($ per 1M tokens) — explicitly flagged as illustrative
W = {'cache_read_input_tokens': 0.20 / 1e6, 'input_tokens': 2.00 / 1e6,
     'cache_creation_input_tokens': 0.0, 'output_tokens': 12.00 / 1e6}

ST = json.load(open('harness/results/state.json'))
S9 = json.load(open('eval_rep1/out/s9_process.json'))
exec(open('eval_rep1/scripts/runs.py').read())


def ts(x):
    if isinstance(x, dict):
        x = x['$date']
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00')).timestamp()


out = {}
for arm in ('arm1', 'arm2', 'arm3'):
    run = ARM_RUN[arm]
    t0 = ts(ST['runs'][run]['started'])
    stream = (json.loads(l) for l in open(f'harness/results/{run}/stream.jsonl') if l.strip().startswith('{'))
    calls = sorted((c for c in AR.stream_calls(stream, brain_dir=Path(f'harness/results/{run}/brain_transcripts')) if c[0]),
                   key=lambda c: c[0])
    total = S9[run]['api_equiv_cost_usd']
    w = [sum(W[k] * u.get(k, 0) for k in W) for _, _, u in calls]
    s = sum(w) or 1.0
    cum, cum_tok, h, acc, tok_acc = [], [], [], 0.0, 0
    for (tt, _, u), wi in zip(calls, w):
        acc += wi
        tok_acc += sum(u.get(k, 0) for k in W)
        h.append((tt.timestamp() - t0) / 3600)
        cum.append(total * acc / s)
        cum_tok.append(tok_acc)
    out[arm] = {
        'total_usd': total,
        'total_tokens': cum_tok[-1] if cum_tok else 0,
        'n_calls': len(calls),
        'h': [round(x, 4) for x in h],
        'cum_usd': [round(x, 3) for x in cum],
        'cum_mtok': [round(x / 1e6, 4) for x in cum_tok],
        'pricing_note': S9[run]['api_equiv_cost_note'],
    }
    print(arm, len(calls), f'calls; total ${total:.2f} (illustrative) / {out[arm]["total_tokens"]/1e6:.1f}M tok; '
          'cost at 10/20/30 h:',
          [round(next((c for x, c in zip(h, cum) if x >= T), cum[-1]), 1) for T in (10, 20, 30)])

json.dump(out, open('eval_rep1/out/s9_cost_timeline.json', 'w'))
print('WROTE eval_rep1/out/s9_cost_timeline.json')
