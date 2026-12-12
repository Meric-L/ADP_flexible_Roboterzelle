"""Kennzahlen der Roboter-Wiederholgenauigkeit aus csv/roboter_bilder.csv (liest keine Rohdaten).

Spiegelt tools/wiederholgenauigkeit/bericht.py (ADP_flexible_Roboterzelle, Branch roboter-wiederholgenauigkeit,
Commit e9e3736) und repeatability_eval/metrics.py: Burst-Mittel je (Lauf, Zyklus), RP = l_mean + 3 * s_l
mit s_l = Stichproben-Std (ddof=1) der Abstaende zum Schwerpunkt. Kamera 2D (Brettebene), Flansch 3D (Roboterbasis).
Rauschen: Einzelbilder (kein Burst-Mittel).
"""
import csv
from pathlib import Path

import numpy as np

CSV = Path(__file__).resolve().parent / "csv"


def lesen():
    with open(CSV / "roboter_bilder.csv", newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["verwendet"] == "1"]


def rp(pkt):
    """ISO 9283: dict(n, mean, abst, l, s, rp) in der Einheit der Punkte (mm)."""
    pkt = np.asarray(pkt, float)
    mitte = pkt.mean(axis=0)
    ab = np.linalg.norm(pkt - mitte, axis=1)
    l, s = ab.mean(), ab.std(ddof=1)
    return dict(n=len(pkt), mean=mitte, abst=ab, l=l, s=s, rp=l + 3 * s)


def punkte(r):
    return (np.array([float(r["cam_x_mm"]), float(r["cam_y_mm"])]),
            np.array([float(r["fl_x_mm"]), float(r["fl_y_mm"]), float(r["fl_z_mm"])]))


def zyklen(rows):
    """Burst-Mittel je (Lauf, Zyklus): Liste (cam2, fl3), nach Bildindex sortiert."""
    gr = {}
    for r in sorted(rows, key=lambda r: int(r["index"])):
        gr.setdefault((r["lauf"], r["zyklus"]), []).append(punkte(r))
    return [(np.mean([c for c, _ in v], 0), np.mean([f for _, f in v], 0)) for v in gr.values()]


def serie(rows, name):
    """Kennzahlen Kamera/Flansch einer Serie; rauschen: Einzelbilder, sonst Burst-Mittel je Zyklus."""
    sel = [r for r in rows if r["serie"] == name]
    if name == "rauschen":
        z = [punkte(r) for r in sel]
    else:
        z = zyklen(sel)
    return dict(n=len(z), kam=rp([c for c, _ in z]), fl=rp([f for _, f in z]), zyklen=z,
                n_bilder=len(sel))
