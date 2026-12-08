# Phase 16 DFT diagnostics

These are **method-audit** calculations, not production energies.  All were run
with CP2K 2026.2 (`/opt/micromamba/envs/cp2k/bin/cp2k.popt`) in the local WSL1
environment, one at a time.  The T1 84-atom production templates are in
`../`; they were **not** run locally.

## 1. XC functional audit (water, 50 Ry, TZV2P-MOLOPT-GTH, 12 Å box)

The Phase 15 input used

```
&XC_FUNCTIONAL PBE
  &PBE
    PARAMETRIZATION PBEsol
  &END PBE
&END XC_FUNCTIONAL
```

CP2K prints a warning: *"User requested a shortcut while defining an explicit XC
functional"*.  The audit asks whether PBEsol was actually applied.

| Run | Input | Total energy / Ha | Verdict |
|---|---|---:|---|
| `xc_phase15_style.out` | PBE shortcut + `&PBE PARAMETRIZATION PBEsol` | **−14.462920417083225** | Phase 15 style |
| `xc_pbesol_explicit_nonoshortcut.out` | `&XC_FUNCTIONAL` + `&PBE PARAMETRIZATION PBEsol` | **−14.462920417083225** | exact match → PBEsol confirmed |
| `xc_pbe_only.out` | `&XC_FUNCTIONAL PBE` | −14.533934617565796 | PBE, 0.071 Ha lower |
| `FAILED_xc_pbesol_shortcut.out` | `&XC_FUNCTIONAL PBEsol` | — | invalid enum in CP2K 2026.2 |
| `FAILED_xc_pbe_explicit.out` | `&XC_FUNCTIONAL` + `&PBE PARAMETRIZATION PBE` | — | invalid enum (negative control) |

**Conclusion:** the Phase 15 XC block did apply **PBEsol**; the warning is benign
for this input.  The production templates use the explicit,
warning-free `&XC_FUNCTIONAL` + `&PBE PARAMETRIZATION PBEsol` form.

## 2. REL_CUTOFF audit (water, CUTOFF 50)

| Run | REL_CUTOFF | Total energy / Ha | Δ vs REL50 / Ha |
|---|---:|---:|---:|
| `rel_water_norel_nod3` | default (60) | −14.462920363287994 | +5.38×10⁻⁸ |
| `rel_water_rel50_nod3` | 50 | −14.462920417083225 | 0 |
| `rel_water_rel60_nod3` | 60 | −14.462920419375243 | −2.29×10⁻⁹ |

**Conclusion:** the missing explicit REL_CUTOFF in Phase 15 is not the cause of
the 5.9 Ha T1 difference.  Production inputs still set REL_CUTOFF explicitly.

## 3. D3 damping audit

CP2K 2026.2 defines `TYPE DFTD3` as **zero damping** and `TYPE DFTD3(BJ)` as
Becke–Johnson damping (manual, 2026.2).  The Phase 15 T1 input used
`TYPE DFTD3`, so the executed method was **PBEsol-D3(0)**, not PBEsol-D3(BJ).

Direct evidence from the T1 run (the SCF later aborted for memory, but the D3
setup was written before the abort):

```
Dispersion potential type: DFT-D3
Scaling parameter (s6)    1.0000000000000000
Scaling parameter (s8)    0.61199999999999999
Zero Damping parameter (sr6)   1.3450000000000000
Zero Damping parameter (sr8)   1.0000000000000000
```

(file `t1_cut50_d3zero_verbose_partial.dftd`)

Water-dimer control at 50 Ry:

| Run | Damping | Dispersion energy / Ha |
|---|---|---:|
| `rel_dimer_d3zero` | D3(0) | −0.00057110535159 |
| `rel_dimer_d3bj` | D3(BJ) | −0.00047285050476 |

**Conclusion:** Phase 15's T1 dispersion energy (−0.0818 Ha) belongs to D3(0).
A D3(BJ) T1 energy does **not** exist yet; the production templates request
D3(BJ) explicitly.  The label "PBEsol-D3(BJ)" in the Phase 15 report is a
documentation error, not a completed BJ calculation.

## 4. T1 50/60 Ry and local memory boundary

The Phase 15 Phase 16 re-runs of T1 at 50 Ry with small input changes
(`TYPE DFTD3(BJ)`, explicit REL_CUTOFF, tighter SCF) all aborted at startup with
`SIGSEGV` and `mmap, errno: 12` (exit 139).  The local WSL1 free memory was
4.68 GB at the time; the earlier Phase 15 run had 5.58 GB.  This confirms that
the local memory boundary is not stable and that `BLOCKED_BY_MEMORY` is the
correct local status.  The failed inputs/outputs are kept under
`.tmp/runs/2026-12-08/phase16/cp2k_t1_tests/`; they are not results.

Phase 15's two successful diagnostic points remain:

| Cutoff / Ry | Box / Å | Total energy / Ha | SCF steps |
|---:|---:|---:|---:|
| 50 | 32 | −918.993779782448883 | 16 |
| 60 | 32 | −913.084526429374591 | 15 |

The 5.909253353 Ha difference is not a converged cutoff series; it is a symptom
of an unconverged plane-wave grid for a Zr/O TZVP cluster.  It cannot be used as
an adsorption energy.
