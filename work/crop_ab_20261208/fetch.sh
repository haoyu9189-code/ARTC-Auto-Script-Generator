#!/bin/bash
# Pull only the small result files back. Run by hand, rarely: never poll.
R=/scratch/hwang055/lattice/crop_ab_20261208
cd "$(dirname "$0")" || exit 1
# WildFly may only be reachable through Gekko (2026-12-08: no route from this PC); set JUMP= to go direct
ssh -o BatchMode=yes ${JUMP--J ntu} wfly "cd $R && tar czf - submission.log */feature_data.txt */density_temp.txt */*.out */status.json */gate.json */mesh_seed.txt 2>/dev/null" | tar xzf -
ls */status.json 2>/dev/null | wc -l
