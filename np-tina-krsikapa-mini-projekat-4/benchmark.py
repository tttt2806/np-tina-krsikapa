"""Korak 3: ubrzanje (NumPy / Numba / multiprocessing) uz PROVJERU ISTOG REZULTATA."""
import time
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pipeline import make_data, slow_python, fast_numpy, fast_numba, fast_mp, HAS_NUMBA

N = 200_000          # dovoljno malo da spora verzija zavrsi


def best_of(fn, reps=3):
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter(); out = fn(); ts.append(time.perf_counter() - t0)
    return min(ts), out


def main():
    points, centers = make_data(N)
    impls = {"Python petlja (baza)": lambda: slow_python(points, centers),
             "NumPy": lambda: fast_numpy(points, centers),
             "multiprocessing": lambda: fast_mp(points, centers)}
    if HAS_NUMBA:
        fast_numba(points[:10], centers)  # zagrijavanje (JIT kompilacija)
        impls["Numba (parallel)"] = lambda: fast_numba(points, centers)

    rows, ref = [], None
    for name, fn in impls.items():
        reps = 1 if name.startswith("Python") else 3
        t, (labels, mean) = best_of(fn, reps)
        if ref is None:
            ref = (labels, mean, t)
        ok = bool(np.array_equal(labels, ref[0]) and np.allclose(mean, ref[1]))
        rows.append({"Implementacija": name, "Vrijeme [s]": round(t, 4),
                     "Ubrzanje": round(ref[2] / t, 1), "Isti rezultat": ok})
        print(rows[-1])

    df = pd.DataFrame(rows)
    df.to_csv("results/speedup.csv", index=False)
    open("results/speedup.md", "w").write(df.to_markdown(index=False))

    plt.figure(figsize=(7, 4))
    bars = plt.bar(df["Implementacija"], df["Ubrzanje"], color="#8c3b1f")
    plt.yscale("log"); plt.ylabel("Ubrzanje (x, log skala)")
    plt.title(f"Ubrzanje u odnosu na Python petlju (N={N:,})")
    for b, v in zip(bars, df["Ubrzanje"]):
        plt.text(b.get_x() + b.get_width() / 2, v, f"{v}x", ha="center", va="bottom")
    plt.xticks(rotation=15); plt.tight_layout()
    plt.savefig("results/speedup.png", dpi=150)


if __name__ == "__main__":
    main()