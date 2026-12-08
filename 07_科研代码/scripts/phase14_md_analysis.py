#!/usr/bin/env python3
"""Phase 14 P1: block averaging and RDF analysis for the TIP4P-Ew replicas.

For each seed directory it reads log.lammps (thermo every 250 steps = 0.25 ps),
discards the first 20 ps of production, and reports:
  * mean / SD / autocorrelation time
  * block-averaged SEM for several block lengths (block-length sensitivity)
  * Zr-Owater coordination from zr_water_cn.dat
  * RDF first-peak positions from the last rdf_water_mof.dat block

Then combines the three independent replicas into a 95% CI using
t(0.975, df=2) = 4.303.  Frames are never treated as independent samples.

Usage:
  python phase14_md_analysis.py seed2026120801 seed2026120802 seed2026120803
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
MD = ROOT / "05_载药计算/Phase14_TIP4PEw_MD"
DISCARD_PS = 20.0
DT_PS = 0.25  # 250 steps x 1 fs = 0.25 ps between thermo rows
T975_DF2 = 4.302652729911275


def parse_thermo(path: Path):
    rows = []
    started = False
    for ln in path.read_text(errors="replace").splitlines():
        s = ln.split()
        if len(s) == 10 and s[0].isdigit():
            try:
                rows.append([float(v) for v in s])
                started = True
            except ValueError:
                continue
        elif started and not s:
            continue
    return np.array(rows)


def autocorr_time(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    n = len(x)
    if n < 4 or np.allclose(x, 0):
        return float("nan")
    f = np.fft.rfft(x, n=2 * n)
    ac = np.fft.irfft(f * np.conj(f))[:n]
    ac /= ac[0]
    tau = 1.0
    for k in range(1, n):
        if ac[k] <= 0:
            break
        tau += 2.0 * ac[k]
    return float(tau)


def block_sem(x: np.ndarray, block: int) -> float:
    n = len(x) // block
    if n < 2:
        return float("nan")
    bm = x[: n * block].reshape(n, block).mean(axis=1)
    return float(bm.std(ddof=1) / np.sqrt(n))


def analyze_seed(d: Path):
    arr = parse_thermo(d / "log.lammps")
    if arr.size == 0:
        raise SystemExit(f"no thermo rows in {d}")
    # columns: step time temp press vol density pe ke etotal lx
    time = arr[:, 1] / 1000.0  # ps (time in fs)
    # production was reset to 0; keep only t >= DISCARD_PS
    mask = time >= DISCARD_PS
    data = arr[mask]
    if len(data) < 20:
        raise SystemExit(f"too few production rows in {d}: {len(data)}")
    obs = {
        "temperature_K": data[:, 2],
        "pressure_atm": data[:, 3],
        "volume_A3": data[:, 4],
        "density_g_cm3": data[:, 5],
        "potential_energy_kcal_mol": data[:, 6],
        "lattice_a_A": data[:, 9],
    }
    t = time[mask]
    out = {
        "seed_dir": d.name,
        "production_rows": int(len(data)),
        "production_window_ps": [round(float(t[0]), 2), round(float(t[-1]), 2)],
        "observables": {},
    }
    for k, v in obs.items():
        # units: pressure/volume/etc in native LAMMPS real units
        tau = autocorr_time(v)
        entry = {
            "mean": float(v.mean()),
            "sd": float(v.std(ddof=1)),
            "autocorr_time_samples": tau,
            "autocorr_time_ps": tau * DT_PS,
            "block_sem": {},
        }
        for b_ps in (0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0):
            b = int(round(b_ps / DT_PS))
            if b <= len(v) // 2:
                entry["block_sem"][f"{b_ps:g}ps"] = block_sem(v, b)
        # 95% CI from the 20 ps block SEM as the conservative block length
        b = int(round(20.0 / DT_PS))
        sem20 = block_sem(v, b) if b <= len(v) // 2 else entry["block_sem"].get("10ps")
        if sem20 is not None and np.isfinite(sem20):
            # effective independent blocks; use normal 1.96 as within-trajectory CI
            entry["ci95_within_traj"] = [float(v.mean() - 1.96 * sem20), float(v.mean() + 1.96 * sem20)]
        out["observables"][k] = entry

    # Zr-water coordination (sum over Zr, divide by 24)
    cn_file = d / "zr_water_cn.dat"
    if cn_file.exists():
        cn = []
        for ln in cn_file.read_text().splitlines():
            s = ln.split()
            if len(s) == 2 and s[0].isdigit():
                cn.append(float(s[1]))
        cn = np.array(cn)
        cn = cn[int(0.1 * len(cn)) :]  # drop first 10%
        out["zr_water_coordination"] = {
            "mean_waterO_per_Zr_within_3.4A": float(cn.mean() / 24.0),
            "sd": float(cn[::1].std(ddof=1) / 24.0),
            "n_samples": int(len(cn)),
        }

    # RDF last block
    rdf_file = d / "rdf_water_mof.dat"
    if rdf_file.exists():
        blocks, cur = [], []
        for ln in rdf_file.read_text().splitlines():
            s = ln.split()
            if len(s) == 2 and s[0].isdigit() and s[1] == "200":
                if cur:
                    blocks.append(cur)
                cur = []
            elif len(s) >= 4 and s[0].isdigit() and len(cur) < 200:
                cur.append([float(v) for v in s])
        if cur:
            blocks.append(cur)
        last = np.array(blocks[-1])
        # columns: row r_oo g_oo n_oo r_oh g_oh n_oh r_ozr g_ozr n_ozr r_om1 g_om1 n_om1 ...
        out["rdf_last_block"] = {
            "n_blocks": len(blocks),
            "oo_first_peak": _peak(last[:, 1], last[:, 2], 2.4, 3.4),
            "oh_first_peak": _peak(last[:, 4], last[:, 5], 1.4, 2.2),
            "ozr_max_3_5A": _range_max(last[:, 7], last[:, 8], 2.0, 3.5),
            "ozr_first_wide_peak": _peak(last[:, 7], last[:, 8], 4.0, 9.0),
            "omof_first_peak": _peak(last[:, 10], last[:, 11], 2.0, 6.0),
        }
    return out


def _peak(r, g, lo, hi):
    m = (r >= lo) & (r <= hi)
    if not m.any():
        return None
    i = np.argmax(g[m])
    return {"r_A": round(float(r[m][i]), 3), "g": round(float(g[m][i]), 3)}


def _range_max(r, g, lo, hi):
    m = (r >= lo) & (r <= hi)
    return round(float(g[m].max()), 4) if m.any() else None


def main() -> None:
    seeds = sys.argv[1:] or ["seed2026120801", "seed2026120802", "seed2026120803"]
    results = []
    for s in seeds:
        d = MD / s
        try:
            results.append(analyze_seed(d))
            print("analyzed", s)
        except SystemExit as exc:
            print("SKIP", s, exc)

    combined = {
        "discard_ps": DISCARD_PS,
        "seeds_analyzed": [r["seed_dir"] for r in results],
        "per_seed": results,
    }
    if len(results) >= 2:
        comb = {}
        for k in results[0]["observables"]:
            means = np.array([r["observables"][k]["mean"] for r in results])
            n = len(means)
            sd = means.std(ddof=1)
            sem = sd / np.sqrt(n)
            entry = {
                "n_seeds": n,
                "mean_of_seed_means": float(means.mean()),
                "sd_across_seeds": float(sd),
                "sem_across_seeds": float(sem),
            }
            if n == 3:
                entry["ci95_across_seeds"] = [
                    float(means.mean() - T975_DF2 * sem),
                    float(means.mean() + T975_DF2 * sem),
                ]
            comb[k] = entry
        combined["across_seeds"] = comb
    out_path = MD / "analysis" / "phase14_md_statistics.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(combined, indent=2, ensure_ascii=False), encoding="utf-8")
    print("wrote", out_path)


if __name__ == "__main__":
    main()
