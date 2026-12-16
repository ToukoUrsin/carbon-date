#!/usr/bin/env python3
"""score.py RESULTS.json LLM.json -> numbers: per method TPR, FPR, balanced accuracy, and bootstrap 95% CI of the difference."""
import json, sys, random
res = json.load(open(sys.argv[1])); llm = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
rows = [r for r in res if 'level' in r]
def pred(r, m):
    if m == 'carbon_red': return r['level'] == 'red'
    if m == 'carbon_red_or_amber': return r['level'] in ('red', 'amber')
    if m == 'b2_date_gap': return bool(r.get('b2'))
    if m == 'b3_llm': return bool(llm.get(r['id'], {}).get('faked'))
def stats(rs, m):
    pos = [r for r in rs if r['label'] == 'faked']; neg = [r for r in rs if r['label'] == 'honest']
    tp = sum(pred(r, m) for r in pos); fp = sum(pred(r, m) for r in neg)
    tpr = tp / len(pos) if pos else 0; fpr = fp / len(neg) if neg else 0
    return {'tp': tp, 'pos': len(pos), 'fp': fp, 'neg': len(neg), 'tpr': round(tpr, 3), 'fpr': round(fpr, 3), 'bal_acc': round((tpr + 1 - fpr) / 2, 3)}
methods = ['carbon_red', 'carbon_red_or_amber', 'b2_date_gap'] + (['b3_llm'] if llm else [])
out = {m: stats(rows, m) for m in methods}
random.seed(7)
def boot(a, b, key='bal_acc', n=2000):
    ds = []
    for _ in range(n):
        s = [random.choice(rows) for _ in rows]
        ds.append(stats(s, a)[key] - stats(s, b)[key])
    ds.sort(); return [round(ds[int(0.025 * n)], 3), round(ds[int(0.975 * n)], 3)]
for a in ['carbon_red', 'carbon_red_or_amber']:
    for b in methods[2:]:
        out['diff_%s_vs_%s_bal_acc_ci95' % (a, b)] = boot(a, b)
by = {}
for r in rows:
    k = (r['label'], r.get('kind'))
    by.setdefault('%s/%s' % k, {'n': 0, 'red': 0, 'amber': 0, 'b2': 0})
    d = by['%s/%s' % k]; d['n'] += 1; d['red'] += r['level'] == 'red'; d['amber'] += r['level'] == 'amber'; d['b2'] += bool(r.get('b2'))
out['by_kind'] = by
out['n'] = len(rows); out['errors'] = [r['id'] for r in res if 'error' in r]
print(json.dumps(out, indent=1))
