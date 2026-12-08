#!/bin/bash
# Phase 15 UPA GAFF2 + AM1-BCC parameterization for one microstate.
set -u
state="$1"
nc="$2"
export AMBERHOME=/opt/phase15_ambertools
export PATH="$AMBERHOME/bin:$PATH"
export LD_LIBRARY_PATH="$AMBERHOME/lib:${LD_LIBRARY_PATH:-}"
cd "${PHASE15_UPA_WORKDIR:-/opt/phase15_upa}/$state" || exit 2
antechamber -i lowest.sdf -fi sdf -o "UPA_${state}_gaff2.mol2" -fo mol2 \
  -c bcc -nc "$nc" -m 1 -at gaff2 -s 2 -pf n > antechamber.log 2>&1
rc=$?
echo "antechamber_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -40 antechamber.log; exit "$rc"; fi
parmchk2 -i "UPA_${state}_gaff2.mol2" -f mol2 -o "UPA_${state}_gaff2.frcmod" -s gaff2 > parmchk2.log 2>&1
rc=$?
echo "parmchk2_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -40 parmchk2.log; exit "$rc"; fi
cat > tleap.in <<EOF
source leaprc.gaff2
loadamberparams UPA_${state}_gaff2.frcmod
MOL = loadmol2 UPA_${state}_gaff2.mol2
check MOL
saveamberparm MOL UPA_${state}.prmtop UPA_${state}.inpcrd
savepdb MOL UPA_${state}.pdb
quit
EOF
tleap -f tleap.in > tleap.log 2>&1
rc=$?
echo "tleap_rc=$rc"
tail -30 tleap.log
ls -l
