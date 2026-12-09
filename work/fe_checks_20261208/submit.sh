#!/bin/bash
# Run once on WildFly, then do not poll. Energy job first (1 cpu, no solver token), then three afterany lanes.
export PATH=$PATH:/opt/pbs/bin
R=/scratch/hwang055/lattice/fe_checks_20261208
LOG=$R/submission.log
cd $R && echo "$(date '+%F %T') energy $(qsub energy.pbs)" | tee -a "$LOG"
lane() { prev=$1; shift
  qstat $prev >/dev/null 2>&1 || prev=""  # predecessor already gone: start now
  for t in "$@"; do cd "$R/$t" || exit 1
    if [ -z "$prev" ]; then jid=$(qsub run.pbs); else jid=$(qsub -W depend=afterany:$prev run.pbs); fi
    echo "$(date '+%F %T') $t $jid ${prev:+(after $prev)}" | tee -a "$LOG"; prev=$jid
  done
}
lane 4197305 M_BCC_N1_s080 M_BCC_N1_s067 M_BCC_N1_q100 M_BCC_N2_s080 M_BCC_N2_s067 M_BCC_N2_q100 M_BCC_N3_s080 M_BCC_N3_s067 M_BCC_N3_q100
lane 4197310 M_Auxetic_N1_s080 M_Auxetic_N1_s067 M_Auxetic_N1_q100 M_Auxetic_N2_s080 M_Auxetic_N2_s067 M_Auxetic_N2_q100 M_Auxetic_N3_s080 M_Auxetic_N3_s067 M_Auxetic_N3_q100
lane 4197314 M_CubicRosette_N1_s080 M_CubicRosette_N1_s067 M_CubicRosette_N1_q100 M_CubicRosette_N2_s080 M_CubicRosette_N2_s067 M_CubicRosette_N2_q100 M_CubicRosette_N3_s080 M_CubicRosette_N3_s067 M_CubicRosette_N3_q100
