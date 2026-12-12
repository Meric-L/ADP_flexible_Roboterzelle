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


def lauf_versatz(rows, name="auto"):
    """Versatz zwischen den Laeufen einer Serie (Laeufe = Neuverbinden nach Verbindungsabbruch).

    Je Lauf: Mittel der Burst-gemittelten Zyklen (Kamera 2D, Flansch 3D). Paare: Abstand der Laufmittel.
    Zusaetzlich RP mit je Lauf zentrierten Zyklen (= RP ohne den Lauf-Versatz) zum Vergleich mit der gepoolten RP.
    Rueckgabe: dict(laeufe=[(lauf, n, kam_mittel, fl_mittel)], paare=[(i, j, d_kam, d_fl)], rp_gepoolt, rp_zentriert)."""
    sel = [r for r in rows if r["serie"] == name]
    je = {}
    for r in sel:
        je.setdefault(r["lauf"], []).append(r)
    laeufe = []
    for lauf in sorted(je, key=int):
        z = zyklen(je[lauf])
        laeufe.append((int(lauf), len(z), np.mean([c for c, _ in z], 0), np.mean([f for _, f in z], 0), z))
    paare = [(a[0], b[0], float(np.linalg.norm(b[2] - a[2])), float(np.linalg.norm(b[3] - a[3])))
             for i, a in enumerate(laeufe) for b in laeufe[i + 1:]]
    zen_k = [c - l[2] for l in laeufe for c, _ in l[4]]
    zen_f = [f - l[3] for l in laeufe for _, f in l[4]]
    s = serie(rows, name)
    return dict(laeufe=[l[:4] for l in laeufe], paare=paare,
                rp_gepoolt=(s["kam"]["rp"], s["fl"]["rp"]), rp_zentriert=(rp(zen_k)["rp"], rp(zen_f)["rp"]))
