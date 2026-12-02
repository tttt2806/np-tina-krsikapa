# Mini projekat 4: optimizacija i skaliranje

**Autor:** Tina Krsikapa  
**Tehnologije:** Python, NumPy, multiprocessing, Dask

## 1. Odabrana spora funkcija / pipeline

Pipeline iz k-means algoritma: za svaku od `N` tačaka u 3D prostoru pronaći najbliži od `K = 50` centara
(label + udaljenost), a zatim izračunati **prosječnu udaljenost po klasteru**.
Bazna implementacija (`slow_python` u `pipeline.py`) koristi dvostruku Python petlju, složenost `O(N·K)`.

## 2. Profilisanje uskog grla

Pokretanje: `python3 profile_bottleneck.py` (izlaz se upisuje u `results/profile.txt`).
Korišćeni alati: `timeit` (ponovljena mjerenja) i `cProfile` (sortirano po kumulativnom vremenu).

**Rezultat:** gotovo cijelo vrijeme troši tijelo funkcije `slow_python`, tj. unutrašnja petlja
koja se izvršava `N·K` puta interpretiranim Python kodom, uz veliki broj poziva `math.sqrt`.

**Zaključak profilisanja:** usko grlo je unutrašnja Python petlja. Rješenje je vektorizacija (NumPy)
ili paralelizacija po blokovima podataka.

## 3. Ubrzanje (≥ 5x) uz isti rezultat

Pokretanje: `python3 benchmark.py` (N = 200 000, K = 50, najbolje od 3 mjerenja; bazna verzija 1 mjerenje).
Svaka verzija se poredi s baznom: `labels` moraju biti identični, a prosjeci po klasteru `allclose`.

| Implementacija       | Vrijeme [s] | Ubrzanje | Isti rezultat |
|:---------------------|------------:|---------:|:--------------|
| Python petlja (baza) |      2.0338 |      1.0 | True          |
| **NumPy**            |  **0.1948** | **10.4** | True          |
| multiprocessing      |      0.7843 |      2.6 | True          |

![ubrzanje](results/speedup.png)

NumPy vektorizacija daje **10.4x** ubrzanje uz identičan rezultat, čime je zadovoljen uslov od najmanje 5x.
`multiprocessing` je sporiji od NumPy-ja jer na macOS-u pokretanje procesa i kopiranje podataka između njih
košta više nego što se dobije paralelizacijom za ovako mali skup podataka.

## 4. Skaliranje na veći skup podataka (Dask)

Pokretanje: `python3 dask_scaling.py 20000000` (N = 20 000 000 tačaka, blokovi od 2 000 000).
Dask dijeli niz na blokove, svaki blok obrađuje istom NumPy funkcijom (`assign_numpy`), a prosjek po
klasteru se dobija redukcijom nad svim blokovima. Ubrzanje se računa u odnosu na NumPy na jednoj niti
(≈ 20.1 s), a mjeri se uključujući i generisanje podataka.

| Način | Radnika | Vrijeme [s] | Ubrzanje |
|:------|--------:|------------:|---------:|
| NumPy (1 nit, sve odjednom) | 1 | ≈ 20.1 | 1.00 |
| Dask  | 1 | 19.94 | 1.01 |
| Dask  | 2 | 10.61 | 1.90 |
| Dask  | 4 |  7.10 | 2.84 |
| Dask  | 8 |  5.83 | 3.46 |

![dask](results/dask_scaling.png)

Skaliranje je blizu linearnog do 2 radnika (1.9x), a zatim se usporava (3.46x na 8 radnika). Razlog je
što dio posla (generisanje podataka, redukcija, pristup memoriji) ne raste proporcionalno s brojem niti.

## 5. Zaključak

- Profilisanje je pokazalo da je usko grlo unutrašnja Python petlja (`N·K` iteracija).
- Vektorizacija u NumPy-u daje **10.4x** ubrzanje uz identičan rezultat, bez složenosti u kodu.
- `multiprocessing` je za ovaj problem i veličinu podataka slabiji od NumPy-ja (2.6x) zbog režije
  pokretanja procesa i prenosa podataka.
- Dask omogućava obradu većeg skupa po blokovima i iskorišćava više jezgara: **3.46x** ubrzanje
  na 8 radnika u odnosu na NumPy na jednoj niti, uz isti kod bloka.
- Numba nije mjerena u ovom projektu; NumPy je već ispunio cilj ubrzanja.

## 6. Pokretanje

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
mkdir -p results
python profile_bottleneck.py
python benchmark.py
python dask_scaling.py 20000000
```

## 7. Dokumentovanje rada sa AI

Korišćen je Claude (Anthropic) za pomoć pri izradi projekta: prijedlog pipeline-a, kod implementacija,
skripte za mjerenje i nacrt README-ja.

Upiti (okvirno):
1. *„Mini projekat 4: optimizacija i skaliranje: odabrati sporu funkciju, profilisati usko grlo (timeit, cProfile),
   ubrzati najmanje 5x (NumPy, Numba ili multiprocessing) uz isti rezultat, skalirati Dask-om i napraviti README
   s tabelom, grafikom, zaključkom i upotrijebljenim upitima.“*
2. Upiti za pomoć pri pokretanju na macOS-u (virtuelno okruženje, `python3`, greška s `multiprocessing`
   koja je ispravljena dodavanjem `if __name__ == "__main__":` u `benchmark.py`).

Šta je AI uradio: napisao kod i prvi nacrt izvještaja.  
Šta sam ja uradila: pokrenula sve skripte na svom računaru, provjerila da svi pristupi daju isti rezultat,
ispravila probleme pri pokretanju i unijela stvarno izmjerene rezultate u tabele i grafike.