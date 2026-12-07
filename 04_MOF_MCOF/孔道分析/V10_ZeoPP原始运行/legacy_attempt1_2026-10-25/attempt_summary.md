# V10 Zeo++ batch attempt 1

This initial batch stopped before any model result was accepted because the runner records the CIF coordinate block name, while the first model-record template incorrectly hard-coded `MOF-808_cell`. Existing CIFs legitimately use several block names (`mof808`, `I`, `MOF-808_cell`, etc.). The partial run directories and command logs were preserved under `90_临时文件/V10/zeopp_attempt1/`. They are excluded from the V10 comparison table. The batch builder now reads the selected block from each independently parsed CIF audit.
