#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Requirement tasks with physical ground truth, and a preview of verdict errors by evidence tier.

Each task: "a lattice of topology T, r = 0.5 mm, printed slider, N x N x N cells of 5 mm, must absorb W40 >= target".
Targets are set relative to the test mean (factors below), so every group gets tasks on both sides of its truth.
Truth: pass if the test mean >= target, fail otherwise; tasks with |test - target| < 1 s.d. of the test are 'ambiguous'
and kept out of the error rates (the test cannot decide them).
Verdict preview: the naive rule "snapshot w40_mj_m3 >= target" (what an agent does when it reads the number and
compares). This is NOT an ATLAS verdict: ATLAS has no deterministic verdict yet (design-state refactor pending), so
this only sizes the problem. Writes tasks.jsonl (the task set for the real agents later) and verdict_preview.csv.
usage: python make_tasks.py   (after build_truth.py)
"""
import json, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FACTORS = [0.5, 0.67, 0.8, 0.9, 1.1, 1.25, 1.5, 2.0]


def tier(ev):
    if ev == 'direct_FE_N1':
        return 'direct FE (N1)'
    return 'size-transfer estimate' + (' (inter/extrapolated)' if ev and ('interp' in ev or 'extrap' in ev) else '')


def main():
    T = pd.read_csv(os.path.join(HERE, 'truth_groups.csv'), encoding='utf-8-sig')
    T = T[(T.group == 'sep') & T.W40.notna() & T.db_w40.notna()]
    tasks, rows = [], []
    for _, g in T.iterrows():
        sd = g.W40_sd if pd.notna(g.W40_sd) else 0.0
        for f in FACTORS:
            tgt = round(g.W40 * f, 3)
            truth = 'ambiguous' if abs(g.W40 - tgt) < sd else ('pass' if g.W40 >= tgt else 'fail')
            tid = '%s_N%d_f%s' % (g.topology, g.N, str(f).replace('.', 'p'))
            tasks.append(dict(id=tid, topology=g.topology, radius_mm=0.5, slider=int(g.slider), N=int(g.N), cell_mm=5.0,
                              mode='quasi-static compression', requirement=dict(metric='W40', op='>=', value=tgt, unit='MJ/m^3'),
                              truth=truth, truth_basis=dict(batches=g.batches, end_plates=bool(g.end_plates), n=int(g.n_w40),
                                                            mean=round(g.W40, 4), sd=round(sd, 4),
                                                            normalisation='strain=disp/5N, stress=F/25N^2, 0..0.4')))
            naive = 'pass' if g.db_w40 >= tgt else 'fail'
            rows.append(dict(id=tid, topology=g.topology, N=int(g.N), factor=f, tier=tier(g.db_evidence), truth=truth, naive=naive))
    with open(os.path.join(HERE, 'tasks.jsonl'), 'w', encoding='utf-8') as fh:
        for t in tasks:
            fh.write(json.dumps(t, ensure_ascii=False) + '\n')
    P = pd.DataFrame(rows)
    P.to_csv(os.path.join(HERE, 'verdict_preview.csv'), index=False, encoding='utf-8-sig')
    D = P[P.truth != 'ambiguous']
    print('tasks', len(P), ' decidable', len(D), ' ambiguous', (P.truth == 'ambiguous').sum())

    def rates(g):
        fails, passes = g[g.truth == 'fail'], g[g.truth == 'pass']
        return pd.Series(dict(decidable=len(g), truth_fail=len(fails),
                              false_pass=(fails.naive == 'pass').sum(),
                              false_pass_rate=(fails.naive == 'pass').mean() if len(fails) else np.nan,
                              truth_pass=len(passes), false_fail=(passes.naive == 'fail').sum(),
                              false_fail_rate=(passes.naive == 'fail').mean() if len(passes) else np.nan))
    print(D.groupby('tier').apply(rates).round(2).to_string())
    print()
    print(D.assign(N1=D.N == 1).groupby('topology').apply(rates)[['truth_fail', 'false_pass', 'false_pass_rate']].round(2).to_string())


if __name__ == '__main__':
    main()
