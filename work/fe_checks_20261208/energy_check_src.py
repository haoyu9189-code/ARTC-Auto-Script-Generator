# -*- coding: utf-8 -*-
"""Quasi-static check of the paper runs (referee M2). Run with `abaqus python energy_check.py OUT.csv ROOT [ROOT ...]`
(Abaqus Python 2.7/3; ODB API only, no solver). For every ROOT/*/*.odb: whole-model energies from the history region
'Assembly ASSEMBLY' (ALLKE, ALLIE, ALLWK, ETOTAL), evaluated at nominal strains 0.1, 0.2, 0.3, 0.4 (time = strain/0.6 x step
time, the plate moves to 0.6 strain with a smooth step) plus the maximum of ALLKE/ALLIE over 0.05-0.4 strain; and from the
.sta the percent mass change at the increment closest to 0.4 strain and at the end.
"""
from __future__ import print_function
import csv, glob, os, sys
from odbAccess import openOdb

VARS = ('ALLKE', 'ALLIE', 'ALLWK', 'ETOTAL')
EPS = (0.1, 0.2, 0.3, 0.4)


def at(series, t):
    best = None
    for tt, v in series:
        if best is None or abs(tt - t) < abs(best[0] - t):
            best = (tt, v)
    return best[1] if best else float('nan')


def sta_mass(path, t_target):
    rows = []
    try:
        for line in open(path):
            p = line.split()
            if len(p) >= 9 and p[0].isdigit():
                try:
                    rows.append((float(p[2]), float(p[-1])))
                except ValueError:
                    pass
    except IOError:
        return float('nan'), float('nan')
    if not rows:
        return float('nan'), float('nan')
    return at(rows, t_target), rows[-1][1]


def main():
    out, roots = sys.argv[1], sys.argv[2:]
    fields = ['batch', 'run', 'odb', 'step_time'] + ['%s_e%02d' % (v, int(e * 100)) for e in EPS for v in VARS] + \
             ['ke_ie_max_005_040', 'ke_ie_e40', 'etotal_over_allwk_e40', 'mass_change_pct_e40', 'mass_change_pct_end', 'error']
    w = csv.DictWriter(open(out, 'w'), fieldnames=fields)
    w.writeheader()
    for root in roots:
        for odbp in sorted(glob.glob(os.path.join(root, '*', '*.odb'))):
            row = dict(batch=os.path.basename(os.path.normpath(root)), run=os.path.basename(os.path.dirname(odbp)),
                       odb=os.path.basename(odbp))
            try:
                odb = openOdb(odbp, readOnly=True)
                step = odb.steps[list(odb.steps.keys())[-1]]
                T = step.timePeriod
                row['step_time'] = T
                reg = step.historyRegions['Assembly ASSEMBLY']
                H = dict((v, reg.historyOutputs[v].data) for v in VARS if v in reg.historyOutputs.keys())
                for e in EPS:
                    for v in VARS:
                        row['%s_e%02d' % (v, int(e * 100))] = at(H[v], e / 0.6 * T) if v in H else ''
                ke, ie = dict(H.get('ALLKE', ())), H.get('ALLIE', ())
                r = [ke.get(t, 0.0) / v for t, v in ie if 0.05 / 0.6 * T <= t <= 0.4 / 0.6 * T and v > 0]
                row['ke_ie_max_005_040'] = max(r) if r else ''
                t40 = 0.4 / 0.6 * T
                ie40 = at(ie, t40)
                row['ke_ie_e40'] = at(H['ALLKE'], t40) / ie40 if ie40 else ''
                if 'ETOTAL' in H and 'ALLWK' in H:
                    wk = at(H['ALLWK'], t40)
                    row['etotal_over_allwk_e40'] = at(H['ETOTAL'], t40) / wk if wk else ''
                odb.close()
                row['mass_change_pct_e40'], row['mass_change_pct_end'] = sta_mass(odbp[:-4] + '.sta', t40)
            except Exception as ex:  # keep going; one bad ODB must not stop the table
                row['error'] = repr(ex)[:200]
            w.writerow(row)
            print(row['batch'], row['run'], row.get('ke_ie_max_005_040'), row.get('mass_change_pct_e40'), row.get('error', ''))
            sys.stdout.flush()


if __name__ == '__main__':
    main()
