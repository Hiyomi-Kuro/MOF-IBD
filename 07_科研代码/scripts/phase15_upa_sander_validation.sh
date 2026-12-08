#!/bin/bash
set -u
export AMBERHOME=/opt/phase15_ambertools
export PATH="$AMBERHOME/bin:$PATH"
export LD_LIBRARY_PATH="$AMBERHOME/lib:${LD_LIBRARY_PATH:-}"
for state in neutral N9_plus N17_plus; do
  cd "${PHASE15_UPA_WORKDIR:-/opt/phase15_upa}/$state" || exit 1
  cat > min.in <<'EOF'
GAFF2 gas-phase minimization (topology/geometry sanity only)
&cntrl
  imin=1, maxcyc=2000, ncyc=1000,
  ntb=0, cut=999.0, igb=0,
  ntpr=100, ntwx=0, ntwr=500,
/
EOF
  sander -O -i min.in -p "UPA_${state}_charge_normalized.prmtop" -c "UPA_${state}_charge_normalized.inpcrd" -o sander_min.out -r sander_min.rst -inf sander_min.mdinfo > sander_min_stdout.log 2>&1
  echo "=== $state rc=$? ==="
  grep -E 'NSTEP|FINAL RESULTS|ENERGY|NaN|Infinity|ERROR|FATAL' sander_min.out | tail -8
done
