"""Korak 2: profilisanje uskog grla (timeit + cProfile)."""
import cProfile, pstats, io, timeit
from pipeline import make_data, slow_python

N = 20_000
points, centers = make_data(N)

# timeit
t = timeit.repeat(lambda: slow_python(points, centers), number=1, repeat=3)
print(f"timeit (N={N}): najbolje {min(t):.3f}s od {len(t)} pokretanja")

# cProfile
pr = cProfile.Profile()
pr.enable()
slow_python(points, centers)
pr.disable()
s = io.StringIO()
pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(8)
out = s.getvalue()
print(out)
with open("results/profile.txt", "w") as f:
    f.write(f"timeit N={N}: {min(t):.3f}s\n\n{out}")
