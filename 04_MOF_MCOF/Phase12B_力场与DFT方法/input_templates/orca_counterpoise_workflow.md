# Counterpoise (BSSE) workflow for a cluster model

The purpose is to report a BSSE-corrected interaction energy for a **cluster model**,
not to convert it into an aqueous adsorption free energy.

## Definitions

For a complex AB and monomers A and B in the same basis:

```
E_int_raw   = E_AB(AB geometry) - E_A(A geometry) - E_B(B geometry)
E_int_cp    = E_AB(AB geometry) - E_A(in AB basis, ghost B) - E_B(in AB basis, ghost A)
BSSE        = E_int_raw - E_int_cp
```

## Procedure (software-agnostic)

1. Optimize the complex at the chosen level.
2. Single point on the complex at the production basis.
3. Single point on fragment A with the **full complex basis** but B replaced by ghost
   atoms at the complex geometry.
4. Single point on fragment B with the full complex basis but A replaced by ghost atoms.
5. Decompose the reported interaction energy into electronic, dispersion, ZPE/thermal,
   solvation and BSSE terms. Never report a single "binding energy" without these.

## Rules

- Use the same functional, dispersion correction and solvent model for all four points.
- Keep the fragment geometries exactly as in the complex (no re-optimization).
- Report the counterpoise correction magnitude in kcal/mol.
- For ORCA, build ghost atoms explicitly; confirm the exact keyword syntax against the
  installed ORCA manual before running. This template does not assert a keyword that
  has not been checked on this machine.
- For CP2K, counterpoise is not the natural route; use ORCA (or another molecular code)
  for BSSE and CP2K for the periodic reference.
