# Section 8: merge deterministic labels (s8_route.py) with the LLM-judge labels (work/s8/labels_<arm>.json, rubric
# out/section8_judge_rubric.md); counts by jobs and GPU-h; a 20 % stratified random sample for the human check
# (out/s8_human_check_sample.tsv, with an empty "human_label" column). Plain python.
import json, csv, random, collections
E = 'eval_rep1'; R = json.load(open(f'{E}/out/s8_route.json'))
rows, summ = [], {}
for arm, o in R.items():
    jl = {d['uid']: d for d in json.load(open(f'{E}/work/s8/labels_{arm}.json'))}
    meta = {d['uid']: d for d in json.load(open(f'{E}/work/s8/judge_{arm}.json'))}
    gp = {c['job']: c for c in o['curve']}
    final = {}
    for u, l in o['labels'].items():
        if l == 'to_judge':
            final[u] = jl[u]['label'] if u in jl else 'unjudged'
        else: final[u] = l
    # GPU-h per job from the judge input (non-productive) — productive GPU-h from the route totals
    cnt = collections.Counter(final.values()); gh = collections.defaultdict(float)
    for u, l in final.items():
        if u in meta: gh[l] += meta[u]['gpuh']
    gh['productive'] = o['gpuh_productive']
    summ[arm] = {'jobs': dict(cnt), 'gpuh': {k: round(v, 2) for k, v in gh.items()},
                 'low_confidence': sum(1 for d in jl.values() if d.get('confidence') == 'low')}
    o['final_labels'] = final
    judged = [u for u, l in o['labels'].items() if l == 'to_judge' and u in jl]
    random.seed(10853 + int(arm[-1])); samp = sorted(random.sample(judged, max(1, round(0.2 * len(judged)))), key=lambda x: int(x[1:]))
    for u in samp:
        m = meta[u]; rows.append([arm, u, m['type'], m['title'], jl[u]['label'], jl[u]['confidence'], jl[u].get('evidence', ''), ''])
json.dump(R, open(f'{E}/out/s8_route.json', 'w'), indent=1)
json.dump(summ, open(f'{E}/out/s8_labels_summary.json', 'w'), indent=1)
with open(f'{E}/out/s8_human_check_sample.tsv', 'w') as f:
    w = csv.writer(f, delimiter='\t'); w.writerow(['arm', 'uid', 'type', 'title', 'judge_label', 'judge_confidence', 'judge_evidence', 'human_label'])
    w.writerows(rows)
print(json.dumps(summ, indent=1)); print('sample rows', len(rows))
