# Phase 14 P1 analysis — how to finalize after the three seeds finish

The three 200 ps NPT replicas are launched sequentially by
`../run_all_seeds.sh` (background, `setsid nohup`). Each seed writes its own
`log.lammps`, `rdf_water_mof.dat`, `zr_water_cn.dat`, `dump_production.lammpstrj`
and restart. Completion is recorded in `../run_all_seeds.status` as
`all_done_utc=...`.

When `all_done_utc` is present, run (from the project root, project Python):

```powershell
$py = "%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe"
$env:PYTHONPATH = "$PWD\07_科研代码\environments\python-3.12.10-site-packages"
& $py .\07_科研代码\scripts\phase14_md_analysis.py
```

That rewrites `phase14_md_statistics.json` with:

- per-seed mean / SD / autocorrelation time / block-SEM vs block length;
- the 20 ps block-SEM 95% within-trajectory interval;
- across-seed mean, SD, SEM and the 95% CI using t(0.975, df=2) = 4.303.

Frames are never treated as independent samples, and the block SD is never
reported as a 95% CI.

If only two seeds are present, the script still writes per-seed statistics but
omits the across-seed 95% CI (n=2 cannot use the t(2) factor). Do not fill the
missing seed by copying another trajectory.
