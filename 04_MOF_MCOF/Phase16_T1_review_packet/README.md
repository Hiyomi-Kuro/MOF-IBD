# Phase 16 T1 review packet

**Status:** `STRUCTURE_CHEMISTRY_REVIEW_PENDING`  
**Approval:** `NOT_APPROVED_BY_HUMAN_STRUCTURAL_CHEMIST`

This packet regenerates and extends the Phase 15 T1 review packet.  It keeps
T1_v1 and T1_v2 byte-for-byte, adds T1_v3 (corrected methyl-H torsion objective)
and an optional T1_BTC_edge candidate.  Nothing here is an approval.

## Files

| File | Content |
|---|---|
| `T1_atom_table.csv` | 84 atoms of T1_v3: element, role, coordinates, neighbours, v1/v2 displacements |
| `T1_coordination_table.csv` | six Zr, eight O each, Zr-O distances and O roles |
| `T1_charge_accounting.csv` | formal-charge accounting (0) |
| `T1_bond_lengths.csv` | Zr-O / C-O / C-C / C-H / O-H / Zr-Zr statistics |
| `T1_carboxylate_modes.csv` | 12 carboxylates, each O-Zr count |
| `T1_zr_zr_pairs.csv` | 15 Zr-Zr pairs and bridging O |
| `T1_methyl_geometry.csv` | v1/v2/v3 H-C-C, H-C-H, C-H |
| `T1_methyl_scan_phase16.csv` | 6 methyls x 24 torsions, all contacts |
| `T1_v2_v3_methyl_comparison.csv` | v2 vs v3 chosen torsion and clearances |
| `T1_nonbonded_contacts_phase16.csv` | whole-cluster 1-4+ contacts |
| `T1_atom_displacements_phase16.csv` | v1->v2, v1->v3, v2->v3 per atom |
| `T1_geometry_audit_phase16.json` | audit summary and SHA-256 |
| `T1_v3_candidate.xyz` | candidate with corrected methyl-H torsion |
| `T1_source_sha256.csv` | CIF, v1, v2, v3, BTC-edge SHAs |
| `T1_review_form.md` / `.csv` | blank human review form |
| `BTC_edge/` | optional BTC-edge candidate + build/check JSON |
| `DFT_inputs_and_diagnostics.md` | input/method audit pointers |

## Boundary

T1 is a geometric cut from the theoretical Yang 2021 Model I cell, not an
experimental MOF-808 crystal.  The acetate cap is not a BTC linker.  T1_v3 has
no DFT optimisation, no frequency, no BSSE and no human sign-off.
