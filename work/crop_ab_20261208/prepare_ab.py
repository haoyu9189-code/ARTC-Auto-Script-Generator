#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batches A and B for the v6 size-effect paper (two competing 1/N boundary terms), 2026-12-08. User approved 2026-12-08 ("先做 A 和 B").

A  cut (cropped on all faces) Auxetic / BCC / Octet_truss, N1-N5, measured card E1334: the cut-model b of these three
   came from older-card runs, so every cut model in the paper ends up on one card.
B  cut BCC / Auxetic, N2-N5, the two lattice-plate Tie constraints removed: plates touch the lattice only through
   the general contact already in the deck (IntProp-1, friction 0.15, hard, contact stiffness scale 5.0).
   Tests whether their large positive b is an artefact of tied plates.

Same generator, protocol, gate, walltime and memory as ../crop_more_20261109 (hashes asserted equal to the uncropped
batch). Deck edits: mesh retry, remote chdir, and for B the Tie block only.
Note on density: the deck writes volume/1000 to density_temp.txt whatever N is; the cut relative density is
volume / (5N)^3, i.e. reported value * 1000 / (125 N^3). Recompute it from the reported value.
usage: python prepare_ab.py           (python only, no Abaqus)
       python prepare_ab.py --local DIR TAG   write one deck with chdir to DIR for a local CAE + gate check
"""
import datetime, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
UNCROP = os.path.join(ROOT, 'work', 'uncrop_n1to5_20261102')
sys.path.insert(0, ROOT)
sys.path.insert(0, UNCROP)
from script_generator import AbaqusScriptGenerator  # noqa: E402
from prepare import CELL, R, SLIDER, ANALYSIS, GATE, NS, MESH_OLD, MESH_NEW, CUT1_OLD, CUT2_START, PLATE_OLD, PBS, WALL, MEM, sha  # noqa: E402

REMOTE_ROOT = '/scratch/hwang055/lattice/crop_ab_20261208'
CASES = ([(t, n, 'A') for t in ('Auxetic', 'BCC', 'Octet_truss') for n in NS] +
         [(t, n, 'B') for t in ('BCC', 'Auxetic') for n in NS if n >= 2])
TIE_START = '# ==========================================================\n# TIE CONSTRAINTS\n'
TIE_END = '# ==========================================================\n# GENERAL CONTACT\n'
TIE_NOTE = ('# TIE CONSTRAINTS removed (batch B, 2026-12-08): plates act on the lattice only through GeneralContact '
            '(IntProp-1, friction 0.15)\n\n')


def tag_of(topo, n, batch):
    return '%s_N%d%s' % (topo, n, '_untied' if batch == 'B' else '')


# B first in two lanes: a gate failure on an untied deck shows up early and costs one preprocess.
LANES = [[tag_of('Auxetic', n, 'A') for n in NS],
         [tag_of('BCC', n, 'A') for n in NS],
         [tag_of('Octet_truss', n, 'A') for n in NS],
         [tag_of('BCC', n, 'B') for n in NS if n >= 2],
         [tag_of('Auxetic', n, 'B') for n in NS if n >= 2]]

SUBMIT = '''#!/bin/bash
# Five afterany lanes, at most 5 jobs (60 tokens) at once. Run once on WildFly, then do not poll.
export PATH=$PATH:/opt/pbs/bin
R={root}
LOG=$R/submission.log
lane() {{ prev=""
  for t in "$@"; do cd "$R/$t" || exit 1
    if [ -z "$prev" ]; then jid=$(qsub run.pbs); else jid=$(qsub -W depend=afterany:$prev run.pbs); fi
    echo "$(date '+%F %T') $t $jid ${{prev:+(after $prev)}}" | tee -a "$LOG"; prev=$jid
  done
}}
{lanes}
'''

FETCH = '''#!/bin/bash
# Pull only the small result files back. Run by hand, rarely: never poll.
R={root}
cd "$(dirname "$0")" || exit 1
ssh -o BatchMode=yes wfly "cd $R && tar czf - submission.log */feature_data.txt */density_temp.txt */*.out */status.json */gate.json */mesh_seed.txt 2>/dev/null" | tar xzf -
ls */status.json 2>/dev/null | wc -l
'''


def build(gen, topo, n, batch, jdir, chdir_to):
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
    for s in (CUT1_OLD, CUT2_START, PLATE_OLD, MESH_OLD):
        assert txt.count(s) == 1, (topo, n, s)
    txt = txt.replace(MESH_OLD, MESH_NEW)
    if batch == 'B':
        assert txt.count(TIE_START) == 1 and txt.count(TIE_END) == 1 and txt.count('.Tie(') == 2, (topo, n, 'tie')
        i, j = txt.index(TIE_START), txt.index(TIE_END)
        assert i < j
        txt = txt[:i] + TIE_NOTE + txt[j:]
        assert '.Tie(' not in txt and "assignments=((GLOBAL, SELF, 'IntProp-1'), )" in txt
        assert 'frictionCoeff' not in txt or 'table=((0.15, ), )' in txt, (topo, n, 'friction')
    txt, k = re.subn(r'os\.chdir\(r"[^"]*"\)', lambda m: 'os.chdir(r"%s")' % chdir_to, txt)
    assert k == 1, (topo, n, 'chdir', k)
    open(pre, 'w', encoding='utf-8', newline='\n').write(txt)
    ptxt = open(post, encoding='utf-8-sig').read().replace('\r\n', '\n')
    ptxt, k = re.subn(r'os\.chdir\(r"[^"]*"\)', lambda m: 'os.chdir(r"%s")' % chdir_to, ptxt)
    assert k == 1, (topo, n, 'post chdir', k)
    open(post, 'w', encoding='utf-8', newline='\n').write(ptxt)
    return job, pre, post


def main():
    gen = AbaqusScriptGenerator()
    if len(sys.argv) > 1 and sys.argv[1] == '--local':
        d, tag = os.path.abspath(sys.argv[2]), sys.argv[3]
        (topo, n, batch), = [c for c in CASES if tag_of(*c) == tag]
        print(build(gen, topo, n, batch, d, d))
        return
    sources = {f: sha(os.path.join(ROOT, f)) for f in ('script_generator.py', 'structure_set.py', 'config.py')}
    base = json.load(open(os.path.join(UNCROP, 'manifest.json'), encoding='utf-8'))
    assert sources == base['generator_sources_sha256'], 'generator differs from the uncropped batch'
    shutil.copy(GATE, os.path.join(HERE, 'check_inp.py'))
    assert sha(os.path.join(HERE, 'check_inp.py')) == base['check_inp_sha256'], 'gate differs from the uncropped batch'
    manifest = []
    for topo, n, batch in CASES:
        tag = tag_of(topo, n, batch)
        jdir, remote = os.path.join(HERE, tag), REMOTE_ROOT + '/' + tag
        job, pre, post = build(gen, topo, n, batch, jdir, remote)
        ptext = PBS.format(tag=tag, job=job, n=n, wall=WALL[n], mem=MEM[n])
        assert ptext.count('cpus=8 interactive') == 1
        ptext = ptext.replace('uc_', 'ca_' if batch == 'A' else 'cu_').replace(
            'cpus=8 interactive', 'cpus=8 mp_mode=threads interactive')
        pbs = os.path.join(jdir, 'run.pbs')
        open(pbs, 'w', encoding='utf-8', newline='\n').write(ptext)
        manifest.append(dict(tag=tag, batch=batch, topology=topo, N=n, job=job, remote_dir=remote,
                             geometry='cropped all faces', plates='tied' if batch == 'A' else 'untied, general contact friction 0.15',
                             E_MPa=1334, expected_solid_element='C3D4', walltime=WALL[n], mem=MEM[n],
                             preprocess_sha256=sha(pre), postprocess_sha256=sha(post), run_pbs_sha256=sha(pbs)))
        print('OK', tag, job)
    open(os.path.join(HERE, 'submit_chains.sh'), 'w', encoding='utf-8', newline='\n').write(
        SUBMIT.format(root=REMOTE_ROOT, lanes='\n'.join('lane ' + ' '.join(l) for l in LANES)))
    open(os.path.join(HERE, 'fetch.sh'), 'w', encoding='utf-8', newline='\n').write(FETCH.format(root=REMOTE_ROOT))
    json.dump(dict(created=datetime.datetime.now().isoformat(timespec='seconds'),
                   purpose='v6 paper: A = cut models on E1334 for Auxetic/BCC/Octet; B = untied-plate check of b for BCC/Auxetic',
                   protocol=base['protocol'], geometry='cropped on all six faces at +-2.5N, plate as generated',
                   normalisation=base['normalisation'], density_note='density_temp.txt = volume/1000; rho_cut = value*1000/(125 N^3)',
                   slider='8', solver='mp_mode=threads', gate='check_inp.py (same fingerprint 46dc7119...)', lanes=LANES,
                   generator_sources_sha256=sources, check_inp_sha256=sha(os.path.join(HERE, 'check_inp.py')),
                   cases=manifest),
              open(os.path.join(HERE, 'manifest.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('manifest ->', os.path.join(HERE, 'manifest.json'))


if __name__ == '__main__':
    main()
