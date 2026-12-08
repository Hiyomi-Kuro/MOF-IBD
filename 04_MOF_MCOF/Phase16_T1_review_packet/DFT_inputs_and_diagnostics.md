# Phase 16 T1 review packet — DFT inputs and diagnostics

This note points the structural reviewer to the DFT evidence without treating
any diagnostic energy as a production result.

## Phase 15 T1 diagnostic inputs/outputs (unchanged)

| File | Content |
|---|---|
| `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/cut50_box32/T1v2_cut50_box32.inp` | T1 v2, 50 Ry, 32 Å box, PBEsol + `TYPE DFTD3` |
| `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/cut50_box32/T1v2_cut50_box32.out` | E = −918.993779782448883 Ha, 16 SCF steps |
| `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/cut60_box32/T1v2_cut60_box32.inp` | T1 v2, 60 Ry |
| `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/cut60_box32/T1v2_cut60_box32.out` | E = −913.084526429374591 Ha, 15 SCF steps |
| `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/cut70_box32/` | failed start (segfault) |
| `04_MOF_MCOF/Phase15_T1_DFT/cutoff_series/cut50_box40/` | failed start (segfault) |

## Phase 16 method audit (new)

| File | Finding |
|---|---|
| `04_MOF_MCOF/Phase16_DFT/diagnostics/README.md` | audit summary |
| `xc_phase15_style.out` vs `xc_pbesol_explicit_nonoshortcut.out` | XC is PBEsol (exact energy match) |
| `xc_pbe_only.out` | pure PBE differs by 0.071 Ha |
| `t1_cut50_d3zero_verbose_partial.dftd` | D3 is **zero damping** (`sr6=1.345`, `sr8=1.0`) |
| `rel_dimer_d3zero.out` / `rel_dimer_d3bj.out` | D3(0) vs D3(BJ) control |
| `rel_water_norel_nod3.out` / `rel_water_rel50_nod3.out` / `rel_water_rel60_nod3.out` | missing REL_CUTOFF is negligible |

## Production templates (not run)

`04_MOF_MCOF/Phase16_DFT/` contains 250 Ry / TZV2P / D3(BJ) / 40 Å templates
for T1 single point, staged optimisation, frequency, UPA, and the T1–UPA
complex, plus Slurm templates.  They are **not** local results and **not** an
approval of T1.

## Reviewer take-away

- The Phase 15 T1 DFT is `METHOD_DIAGNOSTIC_ONLY`.
- The 50/60 Ry difference (5.909 Ha) is not a converged cutoff series.
- The executed dispersion is D3(0), not D3(BJ).
- No T1 geometry optimisation, frequency or BSSE exists yet.
- T1 remains `STRUCTURE_CHEMISTRY_REVIEW_PENDING`.
