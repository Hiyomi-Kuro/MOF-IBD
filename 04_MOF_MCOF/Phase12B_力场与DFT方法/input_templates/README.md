# DFT input templates: provenance and preconditions

These files are **templates only**. No DFT calculation was run in Phase 12B because
ORCA, CP2K, Gaussian, xTB, CREST, ASE and Multiwfn are all absent from this workspace
(see `00_项目管理/Phase12B_资料与软件状态.csv`).

Do not run a template until:

1. A structural-chemistry reviewer has signed the cluster termination and total charge
   (see `Phase12B_MOF808_Zr6节点DFT模型方案.md` §2).
2. The actual cluster coordinates (from a source CIF or a documented truncation) are
   inserted and their SHA-256 is recorded.
3. The software version and licence are recorded in the run log.

## Parameter provenance

| Item | Baseline | Source |
|---|---|---|
| Periodic functional / basis | PBEsol-D3; DZVP-MOLOPT (Zr), TZVP-MOLOPT (C,H,O,S); 200 Ry | Yang et al. 2021, Mater. Adv. 2, 4246 (local main text) |
| Cluster functional / basis | M06-L; SDD (Zr), def2-TZVP (others) | Yang et al. 2021 (local main text) |
| Cluster cap | acetate around one Zr6 node; methyl C fixed | Yang et al. 2021 (local main text) |
| BSSE | counterpoise, separate monomer/ghost calculations | Project protocol (not in Yang 2021) |
| Solvent | CPCM(water) / SMD(water) | Project protocol |

**Not verified locally:** Conic et al. 2020 cluster details (full text and SI are not in
the workspace; `PAYWALL_USER_ACCESS_REQUIRED`). No Conic parameter is used here.

## Placeholders

`<CHARGE>`, `<MULTIPLICITY>`, `<N_ATOMS>`, `<XYZ_BLOCK>`, `<FUNCTIONAL>`, `<BASIS>`,
`<NPROC>` must be replaced explicitly. A run with a placeholder left in place must be
recorded as `FAILED_INPUT`, not as a result.
