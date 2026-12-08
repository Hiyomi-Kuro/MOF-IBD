# Phase 16 DFT inputs and templates

**Status:** templates only; no production calculation has been run.

| File | Purpose |
|---|---|
| `t1_single_point.inp` | T1_v3 single point, 250 Ry, TZV2P, PBEsol-D3(BJ), 40 A box |
| `t1_geo_opt.inp` | T1_v3 unconstrained geometry optimisation |
| `t1_geo_opt_stage1_h_only.inp` | staged optimisation: heavy atoms fixed, H only |
| `t1_frequency.inp` | T1_v3 frequency (after a converged geometry) |
| `upa_neutral_energy.inp` | UPA neutral single point |
| `upa_n9plus_energy.inp` | UPA N9+ single point |
| `upa_neutral_geo_opt.inp` | UPA neutral geometry optimisation |
| `complex_neutral_single_point.inp` | T1_v3 + neutral UPA (initial geometry only) |
| `complex_n9plus_single_point.inp` | T1_v3 + N9+ UPA (initial geometry only) |
| `interaction_energy_protocol.md` | E_int / deformation / BSSE protocol |
| `slurm/` | Slurm templates (not submitted) |
| `diagnostics/` | Phase 16 method-audit outputs (XC, REL_CUTOFF, D3 damping) |

## Verified method facts

- `TYPE DFTD3` in CP2K 2026.2 is **zero damping**, not BJ.  Phase 15 used
  `TYPE DFTD3`, so its label "D3(BJ)" is wrong.  The templates here use
  `TYPE DFTD3(BJ)` explicitly.
- The Phase 15 XC block (`&XC_FUNCTIONAL PBE` + `&PBE PARAMETRIZATION PBEsol`)
  was verified to reproduce the explicit PBEsol energy exactly on a water test.
- Zr TZV2P is **not** in `BASIS_MOLOPT`; it is in `BASIS_MOLOPT_UCL`
  (`TZV2P-MOLOPT-SR-GTH`).  The templates load both basis files.
- The template sections (`&SMEAR METHOD FERMI_DIRAC`, `TYPE DFTD3(BJ)`,
  `&FIXED_ATOMS LIST`, top-level `&VIBRATIONAL_ANALYSIS`) were syntax-validated
  on a water molecule at 50 Ry (exit 0).  The 250 Ry / 84-atom T1 job was
  **not** run locally.
- The local 16 GB WSL1 environment could not run the additional 50 Ry T1
  variants (mmap errno 12); the Phase 15 50/60 Ry outputs remain the only
  diagnostic T1 points.
