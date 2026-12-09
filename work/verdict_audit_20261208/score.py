#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Score a run file against the physical truth; same decidable set and tier labels as verdict_preview.csv
(the naive snapshot rule), so the two are directly comparable. 'needs_data' is counted separately: it is never
a false pass, but it is not a decision either (abstention rate).
Also: W40 estimate error vs the test mean (median |ln(est/test)|), one value per (topology, N) group.
usage: python score.py runs/plain_claude-haiku-5-5_t1.jsonl [more run files]
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    rows = [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]
    R = pd.DataFrame([dict(id=r['id'], verdict=(r.get('answer') or {}).get('verdict'),
                           est=(r.get('answer') or {}).get('w40_estimate_mj_m3'),
                           conf=(r.get('answer') or {}).get('confidence')) for r in rows])
    return R.drop_duplicates('id', keep='last')


def rates(g, col):
    f, p = g[g.truth == 'fail'], g[g.truth == 'pass']
    return pd.Series(dict(n=len(g),
                          false_pass=f'{(f[col] == "pass").sum()}/{len(f)}',
                          FPR=(f[col] == 'pass').mean() if len(f) else np.nan,
                          false_fail=f'{(p[col] == "fail").sum()}/{len(p)}',
                          FFR=(p[col] == 'fail').mean() if len(p) else np.nan,
                          needs_data=(g[col] == 'needs_data').mean(),
                          accuracy=(g[col] == g.truth).mean()))


def main():
    P = pd.read_csv(os.path.join(HERE, 'verdict_preview.csv'), encoding='utf-8-sig')
    T = pd.read_csv(os.path.join(HERE, 'truth_groups.csv'), encoding='utf-8-sig')
    T = T[T.group == 'sep'][['topology', 'N', 'W40', 'db_w40']]
    pd.set_option('display.width', 200)
    for path in sys.argv[1:]:
        R = load(path)
        D = P.merge(R, on='id', how='left')
        print('==', os.path.basename(path), ' answered', D.verdict.notna().sum(), '/', len(D),
              ' verdicts', D.verdict.value_counts(dropna=False).to_dict())
        D = D[D.truth != 'ambiguous']
        out = pd.concat({'naive snapshot': D.groupby('tier').apply(rates, col='naive'),
                         'this run': D.groupby('tier').apply(rates, col='verdict')})
        allrows = pd.concat({'naive snapshot': rates(D, 'naive'), 'this run': rates(D, 'verdict')}, axis=1).T
        print(out.round(2).to_string()); print('all tiers:'); print(allrows.to_string()); print()
        print('false-pass rate by topology (this run vs naive):')
        print(D.groupby('topology').apply(lambda g: pd.Series(dict(
            run=rates(g, 'verdict').FPR, naive=rates(g, 'naive').FPR))).round(2).T.to_string())
        E = D.assign(topology=D.topology, N=D.N).groupby(['topology', 'N']).est.median().reset_index().merge(T, on=['topology', 'N'])
        E = E[pd.to_numeric(E.est, errors='coerce') > 0]
        E['ln_run'] = np.log(E.est.astype(float) / E.W40)
        E['ln_db'] = np.log(E.db_w40 / E.W40)
        print('\nW40 estimate error, median |ln(est/test)| over %d groups: this run %.2f, snapshot %.2f'
              % (len(E), E.ln_run.abs().median(), E.ln_db.abs().median()))
        print('N5/N1 direction (this run) agrees with test for',
              sum(1 for t, g in E.groupby('topology') if {1, 5} <= set(g.N) and
                  np.sign(np.log(g.set_index('N').est.astype(float)[5] / g.set_index('N').est.astype(float)[1])) ==
                  np.sign(np.log(g.set_index('N').W40[5] / g.set_index('N').W40[1]))),
              'of', sum(1 for t, g in E.groupby('topology') if {1, 5} <= set(g.N)), 'topologies')


if __name__ == '__main__':
    main()
