#!/bin/bash
set -u
export AMBERHOME=/opt/phase15_ambertools
export PATH="$AMBERHOME/bin:$PATH"
export LD_LIBRARY_PATH="$AMBERHOME/lib:${LD_LIBRARY_PATH:-}"
PROJECT_ROOT=$(cd "$(dirname "$0")/../.." && pwd)
BASE=/opt/phase15_smallmols
for name in pyridine acetamide trifluoroethane pyrrolidine imidazolium; do
  nc=0
  if [ "$name" = "imidazolium" ]; then nc=1; fi
  cd "$BASE/$name" || exit 1
  antechamber -i input.sdf -fi sdf -o mol.mol2 -fo mol2 -c bcc -nc "$nc" -m 1 -at gaff2 -s 2 -pf n > antechamber.log 2>&1
  echo "$name antechamber_rc=$?"
  parmchk2 -i mol.mol2 -f mol2 -o mol.frcmod -s gaff2 > parmchk2.log 2>&1
  echo "$name parmchk2_rc=$?"
  cat > tleap.in <<EOF
source leaprc.gaff2
loadamberparams mol.frcmod
MOL = loadmol2 mol.mol2
check MOL
saveamberparm MOL mol.prmtop mol.inpcrd
quit
EOF
  tleap -f tleap.in > tleap.log 2>&1
  echo "$name tleap_rc=$?"
  cat > min.in <<'EOF'
small-molecule route check
&cntrl
  imin=1, maxcyc=500, ncyc=250,
  ntb=0, cut=999.0, igb=0,
  ntpr=100, ntwx=0, ntwr=0,
/
EOF
  sander -O -i min.in -p mol.prmtop -c mol.inpcrd -o sander_min.out -r sander_min.rst > sander.log 2>&1
  echo "$name sander_rc=$?"
  /opt/phase15_ambertools/bin/python "$PROJECT_ROOT/.tmp/runs/2026-12-08/phase15/smallmol_summary.py" "$BASE/$name" "$nc"
done
