#!/bin/bash
# Pull only the small result files back. Run by hand, rarely: never poll.
R=/scratch/hwang055/lattice/fe_checks_20261208
cd "$(dirname "$0")" || exit 1
ssh -o BatchMode=yes ${JUMP--J ntu} wfly "cd $R && tar czf - submission.log energy_summary.csv energy_check.out */feature_data.txt */*.out */status.json */gate.json */mesh_seed.txt 2>/dev/null" | tar xzf -
ls */status.json 2>/dev/null | wc -l
