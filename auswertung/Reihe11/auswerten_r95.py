"""WF3 als 95-%-Radius (Reihe 11): liest nur csv/reihe11_ablage.csv, schreibt csv/reihe11_r95.csv.

Radialer Fehler r = sqrt(dx^2 + dy^2) im Blatt-KS. Je Layer ueber alle Posen (gepoolte Einzelversuche, gleiche Ausschluesse wie die Ablage-CSV):
(a) empirisch: 95. Perzentil von r, numpy-Interpolation "linear" (Typ 7, Position (n-1)*0,95);
(b) modellbasiert: Monte Carlo, N = 10^6 Ziehungen aus einer Mischung ueber Posen, je Pose bivariate Normalverteilung mit dem Posenmittel (dx, dy)
    und der Stichprobenkovarianz der Pose (ddof=1; bei n < 3 die gepoolte Kovarianz innerhalb der Posen, Freiheitsgrad-gewichtet);
    Posengewicht = Anzahl der Versuche; fester Seed. R95 = 95. Perzentil (linear) der gezogenen Radien.
(c) nur Streuung: wie (b), aber jede Pose um ihr Mittel zentriert (Praezision ohne Versatz).
Ausserdem Anteil der Ablagen mit r <= 5 mm (Wunschforderung WF3, seit 14.12.2026; vorher 3 mm).
"""
import csv
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
ZIEL_MM = 5.0
N_MC = 10 ** 6
SEED = 20261128


def lesen(pfad):
    with open(pfad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def r95_modell(gruppen, rng):
    """gruppen: Liste (n, 2)-Arrays je Pose."""
    fg = sum(len(g) - 1 for g in gruppen)
    gepoolt = sum((g - g.mean(0)).T @ (g - g.mean(0)) for g in gruppen) / fg
    w = np.array([len(g) for g in gruppen], float)
    w /= w.sum()
    mu = np.array([g.mean(0) for g in gruppen])
    wurzeln = []
    for g in gruppen:
        c = np.cov(g.T, ddof=1) if len(g) >= 3 else gepoolt
        ev, V = np.linalg.eigh(c)
        wurzeln.append(V @ np.diag(np.sqrt(np.clip(ev, 0, None))))
    wurzeln = np.array(wurzeln)
    idx = rng.choice(len(gruppen), size=N_MC, p=w)
    z = rng.standard_normal((N_MC, 2))
    xy = mu[idx] + np.einsum("nij,nj->ni", wurzeln[idx], z)
    return np.percentile(np.hypot(xy[:, 0], xy[:, 1]), 95)


def main():
    rows = lesen(HIER / "csv/reihe11_ablage.csv")
    out = []
    for layer in (1, 2):
        posen = sorted({r["pose_label"] for r in rows if int(r["layer"]) == layer})
        gruppen = [np.array([[float(r["dx_mm"]), float(r["dy_mm"])] for r in rows
                             if r["pose_label"] == p and int(r["layer"]) == layer]) for p in posen]
        xy = np.vstack(gruppen)
        rad = np.hypot(xy[:, 0], xy[:, 1])
        emp = np.percentile(rad, 95)
        mod = r95_modell(gruppen, np.random.default_rng(SEED + layer))
        # (c) nur Praezision: dasselbe Modell mit jeder Pose um ihr Mittel zentriert, also R95, wenn alle
        #     systematischen Versaetze behoben waeren (Bewertung WF3, Kap. 6).
        streu = r95_modell([g - g.mean(0) for g in gruppen], np.random.default_rng(SEED + 10 + layer))
        out.append(dict(layer=layer, n=len(rad), n_im_kreis=int((rad <= ZIEL_MM).sum()),
                        anteil_im_kreis=round((rad <= ZIEL_MM).mean(), 4), r95_empirisch_mm=round(emp, 3),
                        r95_modell_mm=round(mod, 3), a3_empirisch=int(emp <= ZIEL_MM), a3_modell=int(mod <= ZIEL_MM),
                        r95_nur_streuung_mm=round(streu, 3), n_mc=N_MC, seed=SEED + layer))
        print(out[-1])
    with open(HIER / "csv/reihe11_r95.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
