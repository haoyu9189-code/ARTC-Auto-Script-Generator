#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ground-truth table for the verdict-audit paper (2nd paper, 2026-12-08), plus a first ATLAS-snapshot comparison.

Truth = physical compression tests, one row per (topology, N, group):
  sep  = September-December batches with ~1 mm end plates (20260904/0915/0923/0925, Octet = 20261204 retest)
  apr  = April batch 20260422, free ends, no end plates (secondary; Octet there is reference only)
W40 in lattice coordinates: strain = disp/5N, stress = F/25N^2, integrated 0..0.4 (MJ/m^3); blank if the test
did not reach 0.4 (never extrapolated). Only specimens with use_in_mean (12-04 Octet always) enter the means.
SEA (kJ/kg) = W40 * (5N)^3 / lattice mass, lattice mass from mass_20261206 (end plates removed); provisional.

ATLAS side is read-only: the published snapshot records (w40_mj_m3, same 0..0.4 integral, but legacy material card
HIST-N1 and N>1 = size_transfer_estimate, not FE) at r = 0.5 mm and the printed slider.
usage: python build_truth.py
"""
import gzip, json, os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'outputs', '尺寸效应数据_20261105')
MASS = os.path.join(ROOT, 'work', 'size_effect_paper_20261102', 'mass_20261206', 'per_specimen_mass.csv')
SNAP = os.path.join(ROOT, 'published', 'lattice-database', 'dist', 'data', 'records.json.gz')
# printed slider (README of the data folder): these four printed and modelled at slider 4, the rest at slider 8
SLIDER4 = {'Diamond', 'Rhombic', 'Kelvin', 'WeairePhelan'}


def group_rows(path, group, plates):
    L = pd.read_csv(path, encoding='utf-8-sig')
    L = L[L.use_in_mean.astype(bool) | (L.batch == 20261204)].copy()
    L['group'], L['end_plates'] = group, plates
    L['slider_printed'] = [4 if t in SLIDER4 else 8 for t in L.topology]
    return L


def main():
    sep = group_rows(os.path.join(DATA, '2_实验_9月_有上下底', '试样清单.csv'), 'sep', True)
    apr = group_rows(os.path.join(DATA, '1_实验_4月_无上下底', '试样清单.csv'), 'apr', False)
    M = pd.read_csv(MASS)[['record_id', 'm_lat', 'SEA', 'rho_meas']]
    S = pd.concat([sep.merge(M, on='record_id', how='left'), apr], ignore_index=True)
    S.to_csv(os.path.join(HERE, 'truth_specimens.csv'), index=False, encoding='utf-8-sig')

    def agg(g):
        w = g.W40_lattice.dropna()
        s = g.SEA.dropna() if 'SEA' in g else pd.Series(dtype=float)
        return pd.Series(dict(batches='/'.join(str(b) for b in sorted(g.batch.unique())), slider=int(g.slider_printed.iloc[0]),
                              end_plates=bool(g.end_plates.iloc[0]), n_spec=len(g), n_w40=len(w),
                              W40=w.mean() if len(w) else np.nan, W40_sd=w.std() if len(w) > 1 else np.nan,
                              n_sea=len(s), SEA=s.mean() if len(s) else np.nan, SEA_sd=s.std() if len(s) > 1 else np.nan,
                              rho_meas=g.rho_meas.mean() if 'rho_meas' in g else np.nan,
                              octet_note='retest 20261204' if (g.topology.iloc[0] == 'Octet_truss' and g.group.iloc[0] == 'sep')
                              else ('reference only' if g.topology.iloc[0] == 'Octet_truss' else '')))
    T = S.groupby(['group', 'topology', 'N']).apply(agg).reset_index()

    # ATLAS snapshot, read-only
    R = json.load(gzip.open(SNAP))
    idx = {(r['topology'], r['n'], round(r['radius'], 3), r['slider']): r for r in R if r.get('mode', 'StaCompre') == 'StaCompre'}
    for col in ('db_w40', 'db_evidence', 'db_protocol', 'db_material'):
        T[col] = None
    for i, t in T.iterrows():
        r = idx.get((t.topology, int(t.N), 0.5, int(t.slider)))
        if r:
            T.loc[i, ['db_w40', 'db_evidence', 'db_protocol', 'db_material']] = [
                r.get('w40_mj_m3'), r.get('evidence_tier'), r.get('ratio_protocol_id') or r.get('base_protocol_id'), r.get('material_identity')]
    T['db_over_test'] = T.db_w40.astype(float) / T.W40
    T.to_csv(os.path.join(HERE, 'truth_groups.csv'), index=False, encoding='utf-8-sig')

    # size-transfer check: N5/N1 and N2/N5, test vs snapshot, end-plate group only
    out = []
    for topo, g in T[T.group == 'sep'].groupby('topology'):
        g = g.set_index('N')
        if not {1, 2, 5} <= set(g.index):
            continue
        r = lambda c, a, b: float(g.loc[a, c]) / float(g.loc[b, c]) if pd.notna(g.loc[a, c]) and pd.notna(g.loc[b, c]) else np.nan
        out.append(dict(topology=topo, slider=int(g.slider.iloc[0]),
                        test_N5_N1=r('W40', 5, 1), db_N5_N1=r('db_w40', 5, 1),
                        test_N2_N5=r('W40', 2, 5), db_N2_N5=r('db_w40', 2, 5),
                        db_over_test_N1=float(g.loc[1, 'db_over_test']), db_over_test_N5=float(g.loc[5, 'db_over_test'])))
    C = pd.DataFrame(out)
    C['dir_agree_N5_N1'] = np.sign(np.log(C.test_N5_N1)) == np.sign(np.log(C.db_N5_N1))
    C.to_csv(os.path.join(HERE, 'transfer_check.csv'), index=False, encoding='utf-8-sig')
    pd.set_option('display.width', 200)
    print(T[T.group == 'sep'][['topology', 'N', 'slider', 'n_w40', 'W40', 'W40_sd', 'n_sea', 'SEA', 'db_w40', 'db_evidence', 'db_over_test']].round(3).to_string(index=False))
    print()
    print(C.round(2).to_string(index=False))
    print('\nspecimens: sep', (S.group == 'sep').sum(), ' apr', (S.group == 'apr').sum())


if __name__ == '__main__':
    main()
