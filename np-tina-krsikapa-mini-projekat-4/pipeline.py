"""Pipeline: dodjela tacaka najblizem centru (korak iz k-means) + prosjecna udaljenost po klasteru.

Verzije:
  slow_python  - cista Python petlja (bazna, sporo)
  fast_numpy   - vektorizacija (broadcasting)
  fast_numba   - Numba @njit(parallel=True)
  fast_mp      - multiprocessing (podjela na dijelove)
Sve vracaju iste rezultate: (labels, mean_dist_po_klasteru).
"""
import math
import numpy as np


def make_data(n_points: int, n_centers: int = 50, seed: int = 42):
    rng = np.random.default_rng(seed)
    points = rng.random((n_points, 3))
    centers = rng.random((n_centers, 3))
    return points, centers


# ---------- 1) SPORA verzija ----------
def slow_python(points, centers):
    pts = points.tolist()
    cts = centers.tolist()
    labels = []
    dists = []
    for p in pts:
        best_k, best_d = -1, float("inf")
        for k, c in enumerate(cts):
            d = math.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2)
            if d < best_d:
                best_d, best_k = d, k
        labels.append(best_k)
        dists.append(best_d)
    return _aggregate(np.array(labels), np.array(dists), len(cts))


def _aggregate(labels, dists, n_centers):
    sums = np.bincount(labels, weights=dists, minlength=n_centers)
    counts = np.bincount(labels, minlength=n_centers)
    mean = np.divide(sums, counts, out=np.zeros_like(sums), where=counts > 0)
    return labels, mean


# ---------- 2) NumPy ----------
def assign_numpy(points, centers):
    # (n,1,3) - (1,k,3) -> (n,k,3); radimo u blokovima da ne pojedemo RAM
    labels = np.empty(len(points), dtype=np.int64)
    dists = np.empty(len(points))
    step = 20_000
    for i in range(0, len(points), step):
        blk = points[i:i + step]
        d2 = ((blk[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        idx = d2.argmin(axis=1)
        labels[i:i + step] = idx
        dists[i:i + step] = np.sqrt(d2[np.arange(len(blk)), idx])
    return labels, dists


def fast_numpy(points, centers):
    labels, dists = assign_numpy(points, centers)
    return _aggregate(labels, dists, len(centers))


# ---------- 3) Numba ----------
try:
    from numba import njit, prange

    @njit(parallel=True, fastmath=False, cache=True)
    def _assign_numba(points, centers):
        n, k = points.shape[0], centers.shape[0]
        labels = np.empty(n, dtype=np.int64)
        dists = np.empty(n)
        for i in prange(n):
            best_d = 1e300
            best_k = -1
            for j in range(k):
                d = (points[i, 0] - centers[j, 0]) ** 2 \
                    + (points[i, 1] - centers[j, 1]) ** 2 \
                    + (points[i, 2] - centers[j, 2]) ** 2
                if d < best_d:
                    best_d, best_k = d, j
            labels[i] = best_k
            dists[i] = math.sqrt(best_d)
        return labels, dists

    def fast_numba(points, centers):
        labels, dists = _assign_numba(points, centers)
        return _aggregate(labels, dists, len(centers))

    HAS_NUMBA = True
except ImportError:  # numba nije instaliran
    HAS_NUMBA = False
    fast_numba = None


# ---------- 4) multiprocessing ----------
def _mp_worker(args):
    blk, centers = args
    return assign_numpy(blk, centers)


def fast_mp(points, centers, workers=None):
    from multiprocessing import Pool, cpu_count
    workers = workers or cpu_count()
    chunks = np.array_split(points, workers)
    with Pool(workers) as pool:
        res = pool.map(_mp_worker, [(c, centers) for c in chunks])
    labels = np.concatenate([r[0] for r in res])
    dists = np.concatenate([r[1] for r in res])
    return _aggregate(labels, dists, len(centers))
