# Phase 16 Host-Guest interaction-energy protocol

The interaction energy must use the **same** DFT method, basis, pseudopotentials,
cutoff, SCF threshold, D3(BJ) setting and box for the complex and both fragments.

1. Optimise (or select and freeze) the complex geometry.
2. Extract the host coordinates and the guest coordinates **from the complex**
   (no re-optimisation of the fragments).
3. Run three single points with identical settings:
   - `complex_<state>_single_point.inp`
   - `host_at_complex.inp` (T1 fragment, charge 0, multiplicity 1)
   - `guest_at_complex.inp` (UPA fragment, charge 0 or +1, multiplicity 1)
4. Compute

   E_int = E(complex) - E(host) - E(guest)

5. Optional deformation energy:

   dE_def = [E(host at complex geometry) - E(host at host minimum)]
          + [E(guest at complex geometry) - E(guest at guest minimum)]

6. BSSE: run a counterpoise calculation if the HPC CP2K build supports it; otherwise
   report a basis-set sensitivity and state the limitation explicitly.

## Boundaries

- A negative E_int is not an adsorption free energy, a loading, or a release rate.
- Vacuum E_int is not a water-phase free energy.
- Neutral and N9+ E_int values are not directly comparable as "which protonation
  state is more stable in vivo"; the protonation free energy is not included.
- The T1 model is `STRUCTURE_CHEMISTRY_REVIEW_PENDING`; do not run production
  interaction energies before human sign-off.
