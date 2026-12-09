#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Application section of the single paper (v6 + database), 2026-12-08: does the boundary-term size correction
fix the verdicts that a fixed size-transfer ratio gets wrong?

Task set: tasks.jsonl, decidable N = 2-5 tasks of the 8 paper topologies (WeairePhelan has no model terms).
Every arm predicts W40 at N and passes the task if prediction >= target.
  snapshot          ATLAS snapshot value at N (N1 FE x fixed transfer ratio; legacy card)       [naive, as before]
  plain LLM         Haiku 5.5, no tools (runs/plain_claude-haiku-5-5_t1.jsonl), needs_data = no decision
  snapN1 x Eq.4     snapshot N1 FE x model ratio  M(N)/M(1)
  testN1 x fixed    measured N1 coupon x snapshot ratio  db(N)/db(1)
  testN1 x Eq.4     measured N1 coupon x model ratio  M(N)/M(1)
  as-printed FE     uncut FE at N, E1334 (one FE run per N; the expensive reference, not a transfer)
Model ratio, Eq. (3)/(4) of v6:  M(N) = W_cut(N) * rho_p(N)/rho_c(N)  (cut FE times CAD density ratio, i.e. b and a).
The N1-anchored model is the weak end of v6 (N1/5 hits 3/8), so N2-anchored is reported as well.
usage: python corrected.py
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SE = os.path.join(HERE, '..', 'size_effect_paper_20261102')
sys.path.insert(0, os.path.join(SE, 'fig1_render'))
from figstyle import table, ORDER  # noqa: E402


def main():
    M = table()
    M['model'] = M.sim_crop_W40 * M.rho_ratio
    M = M.set_index(['topology', 'N'])
    G = pd.read_csv(os.path.join(HERE, 'truth_groups.csv'), encoding='utf-8-sig')
    G = G[G.group == 'sep'].set_index(['topology', 'N'])
    P = pd.read_csv(os.path.join(HERE, 'verdict_preview.csv'), encoding='utf-8-sig')
    tasks = {t['id']: t for t in map(json.loads, open(os.path.join(HERE, 'tasks.jsonl'), encoding='utf-8'))}
    P['target'] = [tasks[i]['requirement']['value'] for i in P.id]
    R = pd.DataFrame([json.loads(l) for l in open(os.path.join(HERE, 'runs', 'plain_claude-haiku-5-5_t1.jsonl'), encoding='utf-8')])
    P = P.merge(pd.DataFrame(dict(id=R.id, llm=[(a or {}).get('verdict') for a in R.answer])), on='id', how='left')
    P = P[(P.truth != 'ambiguous') & P.topology.isin(ORDER) & (P.N >= 2)].copy()

    MLIB = {t: v['m_lib']['m'] for t, v in json.load(open(os.path.join(SE, 'paper_claims.json'), encoding='utf-8')).items()
            if isinstance(v, dict) and 'm_lib' in v}

    def pred(t, n, arm):
        db = lambda k: float(G.loc[(t, k), 'db_w40'])
        te = lambda k: float(G.loc[(t, k), 'W40'])
        mo = lambda k: float(M.loc[(t, k), 'model'])
        rp = lambda k: float(M.loc[(t, k), 'sim_uncrop_rho'])  # as-printed CAD density on the nominal cube
        out = {'snapshot': db(n), 'snapN1 x Eq.4': db(1) * mo(n) / mo(1), 'as-printed FE': float(M.loc[(t, n), 'sim_uncrop_W40'])}
        for k in (1, 2):
            out['testN%d x none' % k] = te(k)
            out['testN%d x density' % k] = te(k) * (rp(n) / rp(k)) ** MLIB[t]
            out['testN%d x density k1.5' % k] = te(k) * (rp(n) / rp(k)) ** 1.5
            out['testN%d x fixed' % k] = te(k) * db(n) / db(k)
            out['testN%d x Eq.4' % k] = te(k) * mo(n) / mo(k)
            out['testN%d x a only' % k] = te(k) * float(M.loc[(t, n), 'rho_ratio']) / float(M.loc[(t, k), 'rho_ratio'])
            out['testN%d x b only' % k] = te(k) * float(M.loc[(t, n), 'sim_crop_W40']) / float(M.loc[(t, k), 'sim_crop_W40'])
        return out[arm]

    A1 = ['testN1 x none', 'testN1 x density', 'testN1 x a only', 'testN1 x b only', 'testN1 x fixed', 'testN1 x Eq.4', 'as-printed FE', 'snapshot', 'snapN1 x Eq.4']
    A2 = ['testN2 x none', 'testN2 x density', 'testN2 x a only', 'testN2 x b only', 'testN2 x fixed', 'testN2 x Eq.4', 'as-printed FE']
    SENS = ['testN1 x density k1.5', 'testN2 x density k1.5']
    arms = list(dict.fromkeys(A1 + A2 + SENS))
    for a in arms:
        p = np.array([pred(t, n, a) for t, n in zip(P.topology, P.N)])
        P[a] = np.where(p >= P.target, 'pass', 'fail')
        P['pred_' + a] = p

    def rates(g, col):
        f, s = g[g.truth == 'fail'], g[g.truth == 'pass']
        return dict(FP='%d/%d' % ((f[col] == 'pass').sum(), len(f)), FPR=(f[col] == 'pass').mean(),
                    FF='%d/%d' % ((s[col] == 'fail').sum(), len(s)), FFR=(s[col] == 'fail').mean(),
                    abstain=(g[col] == 'needs_data').mean(), acc=(g[col] == g.truth).mean())

    def err(a, ns):
        e = np.array([abs(np.log(pred(t, n, a) / float(G.loc[(t, n), 'W40']))) for t in ORDER for n in ns])
        q1, med, q3 = np.percentile(e, [25, 50, 75])
        return dict(groups=len(e), med_abs_ln=med, q25=q1, q75=q3, median_factor=float(np.exp(med)))

    pd.set_option('display.width', 220)
    Q = P[P.N >= 3]
    T1 = pd.DataFrame({a: {**err(a, (2, 3, 4, 5)), **rates(P, a)} for a in ['llm'] * 0 + A1 + ['testN1 x density k1.5']}).T
    T2 = pd.DataFrame({a: {**err(a, (3, 4, 5)), **rates(Q, a)} for a in A2 + ['testN2 x density k1.5']}).T
    T1.insert(0, 'checks', 'N2-5'); T2.insert(0, 'checks', 'N3-5')
    print('decidable checks: N2-5 %d (fail %d), N3-5 %d (fail %d)' % (len(P), (P.truth == 'fail').sum(), len(Q), (Q.truth == 'fail').sum()))
    print('density exponent m (unit-cell radius sweep):', {t: round(MLIB[t], 2) for t in ORDER})
    print('\nN = 1 anchored (and absolute arms), N2-5:'); print(T1.round(3).to_string())
    print('\nN = 2 anchored, N3-5:'); print(T2.round(3).to_string())
    print('\nplain LLM (Haiku, no tools), N2-5:', rates(P, 'llm'))
    print('\nfalse-pass rate by topology, N2-5:')
    print(pd.DataFrame({a: P.groupby('topology').apply(lambda g: rates(g, a)['FPR']) for a in
                        ['testN1 x none', 'testN1 x density', 'testN1 x fixed', 'testN1 x Eq.4', 'as-printed FE']}).round(2).T.to_string())
    print('\n|ln(pred/test)| by topology, N2-5, N1-anchored:')
    print(pd.DataFrame({a: {t: np.median([abs(np.log(pred(t, n, a) / float(G.loc[(t, n), 'W40']))) for n in (2, 3, 4, 5)]) for t in ORDER}
                        for a in ['testN1 x none', 'testN1 x density', 'testN1 x fixed', 'testN1 x Eq.4']}).round(2).T.to_string())
    P.to_csv(os.path.join(HERE, 'corrected_verdicts.csv'), index=False, encoding='utf-8-sig')
    pd.concat([T1, T2]).to_csv(os.path.join(HERE, 'corrected_summary.csv'), encoding='utf-8-sig')


if __name__ == '__main__':
    main()
