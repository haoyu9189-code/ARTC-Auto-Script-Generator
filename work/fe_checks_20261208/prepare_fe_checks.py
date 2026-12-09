#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""FE verification for the v6 size-effect paper (referee M2), 2026-12-08. User: "Prepare it".

M  mesh convergence of the cut model, the model that gives b. Cut on all faces, tied plates, E1334, same generator,
   protocol and gate as batch A (../crop_ab_20261208). Topologies that carry the regions of the map through b:
   BCC (mainly b), Auxetic (both), CubicRosette (cancellation, most negative b). N = 1, 2, 3. Variants:
     s080  C3D4, structure seed x 0.80 (0.24 mm)
     s067  C3D4, structure seed x 0.67 (0.20 mm)
     q100  C3D10M at the base seed (0.30 mm): element type set again after meshing (the patch of calib_sls1334_20261019);
           gate = check_inp with C3D10M in place of C3D4 (check_inp_c3d10m.py), same fingerprint
   The base (x 1.00, C3D4) already exists: batch A for BCC / Auxetic, crop_more_20261109 for CubicRosette.
   Quantities to report: W40 per variant and the ratios W(1)/W(3), W(2)/W(3) that carry b.
E  energy check (no new solve): energy_check.py reads ALLKE, ALLIE, ALLWK, ETOTAL from every ODB of the paper batches and
   the percent mass change from each .sta (mass scaling is SEMI_AUTOMATIC to a 5e-6 s target increment).
   One small PBS job, 1 cpu.
Lanes: three (one per topology), each started afterany the end of a running A/B lane so the explicit-token load does not
rise above what A/B already use. Inside a lane: N1 variants, then N2, then N3 (cheap results first).
usage: python prepare_fe_checks.py    (python only; writes M_*/ dirs, check_inp_c3d10m.py, submit.sh, fetch.sh, manifest.json)
"""
import datetime, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
UNCROP = os.path.join(ROOT, 'work', 'uncrop_n1to5_20261102')
sys.path.insert(0, ROOT)
sys.path.insert(0, UNCROP)
from script_generator import AbaqusScriptGenerator  # noqa: E402
from prepare import CELL, R, SLIDER, ANALYSIS, GATE, MESH_OLD, MESH_NEW, CUT1_OLD, CUT2_START, PLATE_OLD, PBS, WALL, MEM, sha  # noqa: E402

REMOTE_ROOT = '/scratch/hwang055/lattice/fe_checks_20261208'
TOPOS = ['BCC', 'Auxetic', 'CubicRosette']
NS = [1, 2, 3]
VARIANTS = {'s080': (0.80, 'C3D4'), 's067': (0.67, 'C3D4'), 'q100': (1.00, 'C3D10M')}
# afterany: last job of a running A/B lane (BCC N5, Octet N5, untied BCC N5)
AFTER = {'BCC': '4197305', 'Auxetic': '4197310', 'CubicRosette': '4197314'}
SEED_LINE = 'mesh_size_structure = 0.3 * math.sqrt(radius / 0.5) * (cell_size / 5.0)'
GEN_MARK = '    p.generateMesh()\n'
SET_C3D10M = '    p.setElementType(regions=(c[:],), elemTypes=(elemType3,))  # fe_checks q100: C3D10M after meshing\n'
# energy check reads these batch roots (paper runs: cut and as-printed, all eight topologies, plus batch A/B)
ENERGY_ROOTS = ['uncrop_n1to5_20261102', 'uncrop_more_20261106', 'uncrop_bcc_20261109', 'crop_ref_20261105',
                'crop_more_20261109', 'slider4_20261109', 'crop_ab_20261208']

WALL_UP = {1: WALL[2], 2: WALL[3], 3: WALL[4]}
MEM_UP = {1: MEM[2], 2: MEM[3], 3: MEM[4]}


def tag_of(topo, n, var):
    return 'M_%s_N%d_%s' % (topo, n, var)


def build(gen, topo, n, var, jdir, chdir_to):
    fac, el = VARIANTS[var]
    os.makedirs(jdir, exist_ok=True)
    ok, msg, fn = gen.generate_script(cell_type=topo, cell_size=CELL, cell_radius=R, slider=SLIDER,
                                      output_dir=jdir, mode_type='Compression', analysis_type=ANALYSIS,
                                      batch_mode=False, lattice_array=(n, n, n), flat_output=True)
    assert ok, (topo, n, msg)
    job = os.path.splitext(fn)[0]
    pre, post = os.path.join(jdir, job + '_preprocess.py'), os.path.join(jdir, job + '_postprocess.py')
    txt = open(pre, encoding='utf-8-sig').read().replace('\r\n', '\n')
    assert 'material_obj.Elastic(table=((1334, 0.3),))' in txt and '(29.83, 0.0)' in txt, (topo, n, 'card')
    assert txt.count('setElementType') == 1, (topo, n, 'unexpected post-mesh element patch')
    for s in (CUT1_OLD, CUT2_START, PLATE_OLD, MESH_OLD, SEED_LINE):
        assert txt.count(s) == 1, (topo, n, s)
    txt = txt.replace(MESH_OLD, MESH_NEW)
    if fac != 1.0:
        txt = txt.replace(SEED_LINE, SEED_LINE + ' * %.2f  # fe_checks %s' % (fac, var))
    if el == 'C3D10M':
        # after the lattice mesh and its seed-retry loop, before the plate part is meshed
        mark2 = "    p2 = mdb.models['Model-1'].parts['RigidPlate']\n"
        assert txt.count(mark2) == 1
        txt = txt.replace(mark2, SET_C3D10M + mark2)
    txt, k = re.subn(r'os\.chdir\(r"[^"]*"\)', lambda m: 'os.chdir(r"%s")' % chdir_to, txt)
    assert k == 1, (topo, n, 'chdir', k)
    open(pre, 'w', encoding='utf-8', newline='\n').write(txt)
    ptxt = open(post, encoding='utf-8-sig').read().replace('\r\n', '\n')
    ptxt, k = re.subn(r'os\.chdir\(r"[^"]*"\)', lambda m: 'os.chdir(r"%s")' % chdir_to, ptxt)
    assert k == 1, (topo, n, 'post chdir', k)
    open(post, 'w', encoding='utf-8', newline='\n').write(ptxt)
    return job, pre, post


SUBMIT = '''#!/bin/bash
# Run once on WildFly, then do not poll. Energy job first (1 cpu, no solver token), then three afterany lanes.
export PATH=$PATH:/opt/pbs/bin
R={root}
LOG=$R/submission.log
cd $R && echo "$(date '+%F %T') energy $(qsub energy.pbs)" | tee -a "$LOG"
lane() {{ prev=$1; shift
  for t in "$@"; do cd "$R/$t" || exit 1
    jid=$(qsub -W depend=afterany:$prev run.pbs)
    echo "$(date '+%F %T') $t $jid (after $prev)" | tee -a "$LOG"; prev=$jid
  done
}}
{lanes}
'''

ENERGY_PBS = '''#!/bin/bash
#PBS -N fe_energy
#PBS -P as_mae_kzhou
#PBS -q qintel_wfly
#PBS -l walltime=06:00:00
#PBS -l select=1:ncpus=1:mem=8gb
#PBS -j oe
#PBS -o fe_energy.log
module load abaqus/2023u4
cd "$PBS_O_WORKDIR" || exit 1
abaqus python energy_check.py energy_summary.csv {roots} > energy_check.out 2>&1
echo "done $(date)" >> energy_check.out
'''

FETCH = '''#!/bin/bash
# Pull only the small result files back. Run by hand, rarely: never poll.
R={root}
cd "$(dirname "$0")" || exit 1
ssh -o BatchMode=yes ${{JUMP--J ntu}} wfly "cd $R && tar czf - submission.log energy_summary.csv energy_check.out */feature_data.txt */*.out */status.json */gate.json */mesh_seed.txt 2>/dev/null" | tar xzf -
ls */status.json 2>/dev/null | wc -l
'''


def main():
    gen = AbaqusScriptGenerator()
    sources = {f: sha(os.path.join(ROOT, f)) for f in ('script_generator.py', 'structure_set.py', 'config.py')}
    base = json.load(open(os.path.join(UNCROP, 'manifest.json'), encoding='utf-8'))
    assert sources == base['generator_sources_sha256'], 'generator differs from the uncropped batch'
    shutil.copy(GATE, os.path.join(HERE, 'check_inp.py'))
    assert sha(os.path.join(HERE, 'check_inp.py')) == base['check_inp_sha256'], 'gate differs from the uncropped batch'
    g = open(os.path.join(HERE, 'check_inp.py'), encoding='utf-8').read()
    assert g.count('TYPES = {"C3D4", "R3D4", "MASS"}') == 1
    open(os.path.join(HERE, 'check_inp_c3d10m.py'), 'w', encoding='utf-8', newline='\n').write(
        g.replace('TYPES = {"C3D4", "R3D4", "MASS"}', 'TYPES = {"C3D10M", "R3D4", "MASS"}  # fe_checks q100'))
    manifest, lanes = [], []
    for topo in TOPOS:
        lane = []
        for n in NS:
            for var in VARIANTS:
                tag = tag_of(topo, n, var)
                jdir, remote = os.path.join(HERE, tag), REMOTE_ROOT + '/' + tag
                job, pre, post = build(gen, topo, n, var, jdir, remote)
                p = PBS.format(tag=tag, job=job, n=n, wall=WALL_UP[n], mem=MEM_UP[n])
                assert p.count('cpus=8 interactive') == 1 and p.count('../check_inp.py') == 1
                p = p.replace('uc_', 'fe_').replace('cpus=8 interactive', 'cpus=8 mp_mode=threads interactive')
                if VARIANTS[var][1] == 'C3D10M':
                    p = p.replace('../check_inp.py', '../check_inp_c3d10m.py')
                pbs = os.path.join(jdir, 'run.pbs')
                open(pbs, 'w', encoding='utf-8', newline='\n').write(p)
                manifest.append(dict(tag=tag, topology=topo, N=n, variant=var, seed_factor=VARIANTS[var][0],
                                     element=VARIANTS[var][1], job=job, remote_dir=remote, geometry='cropped all faces',
                                     plates='tied', E_MPa=1334, walltime=WALL_UP[n], mem=MEM_UP[n],
                                     preprocess_sha256=sha(pre), postprocess_sha256=sha(post), run_pbs_sha256=sha(pbs)))
                lane.append(tag)
                print('OK', tag, job)
        lanes.append('lane %s %s' % (AFTER[topo], ' '.join(lane)))
    shutil.copy(os.path.join(HERE, 'energy_check_src.py'), os.path.join(HERE, 'energy_check.py'))
    open(os.path.join(HERE, 'energy.pbs'), 'w', encoding='utf-8', newline='\n').write(
        ENERGY_PBS.format(roots=' '.join('../' + r for r in ENERGY_ROOTS)))
    open(os.path.join(HERE, 'submit.sh'), 'w', encoding='utf-8', newline='\n').write(
        SUBMIT.format(root=REMOTE_ROOT, lanes='\n'.join(lanes)))
    open(os.path.join(HERE, 'fetch.sh'), 'w', encoding='utf-8', newline='\n').write(FETCH.format(root=REMOTE_ROOT))
    json.dump(dict(created=datetime.datetime.now().isoformat(timespec='seconds'),
                   purpose='v6 paper, referee M2: mesh convergence of the cut model (b) and quasi-static energy check',
                   variants=VARIANTS, lanes=lanes, energy_roots=ENERGY_ROOTS,
                   base_runs='x1.00 C3D4: ../crop_ab_20261208 (BCC, Auxetic), ../crop_more_20261109 (CubicRosette)',
                   generator_sources_sha256=sources, check_inp_sha256=sha(os.path.join(HERE, 'check_inp.py')),
                   cases=manifest),
              open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('manifest ->', os.path.join(HERE, 'manifest.json'))


if __name__ == '__main__':
    main()
