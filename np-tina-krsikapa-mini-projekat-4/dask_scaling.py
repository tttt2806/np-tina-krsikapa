"""Korak 4: skaliranje na veci skup podataka pomocu Dask-a + mjerenje ubrzanja.

Primjer: python dask_scaling.py            (N = 50 miliona tacaka)
"""
import sys, time
import numpy as np
import pandas as pd
import dask
import dask.array as da
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pipeline import assign_numpy, make_data

N = int(sys.argv[1]) if len(sys.argv) > 1 else 50_000_000
CHUNK = 2_000_000
centers = make_data(10, n_centers=50)[1]


def block_fn(blk, centers):
    labels, dists = assign_numpy(blk, centers)
    return np.stack([labels.astype(np.float64), dists], axis=1)


def run_numpy():
    t0 = time.perf_counter()          # mjerimo i generisanje podataka (kao kod Dask-a)
    pts = np.random.default_rng(0).random((N, 3))
    out = np.concatenate([block_fn(pts[i:i + CHUNK], centers) for i in range(0, N, CHUNK)])
    return time.perf_counter() - t0, out


def run_dask(workers):
    pts = da.random.default_rng(0).random((N, 3), chunks=(CHUNK, 3))
    res = pts.map_blocks(block_fn, centers, chunks=(pts.chunks[0], (2,)), dtype=np.float64)
    lab, dist = res[:, 0].astype(int), res[:, 1]
    t0 = time.perf_counter()
    with dask.config.set(scheduler="threads", num_workers=workers):
        # sredina udaljenosti po klasteru (reduction nad cijelim skupom)
        mean_d = dask.compute(da.bincount(lab, weights=dist, minlength=50) /
                              da.bincount(lab, minlength=50))[0]
    return time.perf_counter() - t0, mean_d


if __name__ == "__main__":
    import os
    max_w = os.cpu_count()
    rows = []
    t_np, _ = run_numpy()
    rows.append({"Nacin": "NumPy (1 nit, sve u RAM)", "Radnika": 1, "Vrijeme [s]": round(t_np, 2), "Ubrzanje": 1.0})
    for w in sorted({1, 2, 4, max_w}):
        if w > max_w:
            continue
        t, _ = run_dask(w)
        rows.append({"Nacin": "Dask", "Radnika": w, "Vrijeme [s]": round(t, 2), "Ubrzanje": round(t_np / t, 2)})
        print(rows[-1])
    df = pd.DataFrame(rows)
    df.to_csv("results/dask_scaling.csv", index=False)
    open("results/dask_scaling.md", "w").write(df.to_markdown(index=False))
    d = df[df.Nacin == "Dask"]
    plt.figure(figsize=(6, 4))
    plt.plot(d["Radnika"], d["Ubrzanje"], "o-", color="#8c3b1f", label="Dask")
    plt.axhline(1, ls="--", color="gray", label="NumPy baza")
    plt.xlabel("Broj radnika"); plt.ylabel("Ubrzanje (x)")
    plt.title(f"Dask skaliranje, N={N:,}"); plt.legend(); plt.tight_layout()
    plt.savefig("results/dask_scaling.png", dpi=150)
