#!/bin/bash
# Five afterany lanes, at most 5 jobs (60 tokens) at once. Run once on WildFly, then do not poll.
export PATH=$PATH:/opt/pbs/bin
R=/scratch/hwang055/lattice/crop_ab_20261208
LOG=$R/submission.log
lane() { prev=""
  for t in "$@"; do cd "$R/$t" || exit 1
    if [ -z "$prev" ]; then jid=$(qsub run.pbs); else jid=$(qsub -W depend=afterany:$prev run.pbs); fi
    echo "$(date '+%F %T') $t $jid ${prev:+(after $prev)}" | tee -a "$LOG"; prev=$jid
  done
}
lane Auxetic_N1 Auxetic_N2 Auxetic_N3 Auxetic_N4 Auxetic_N5
lane BCC_N1 BCC_N2 BCC_N3 BCC_N4 BCC_N5
lane Octet_truss_N1 Octet_truss_N2 Octet_truss_N3 Octet_truss_N4 Octet_truss_N5
lane BCC_N2_untied BCC_N3_untied BCC_N4_untied BCC_N5_untied
lane Auxetic_N2_untied Auxetic_N3_untied Auxetic_N4_untied Auxetic_N5_untied
