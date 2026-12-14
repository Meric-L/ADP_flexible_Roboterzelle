"""Abbildung Anhang G (fig:tag-einmessen-aufnahme): Handkamerabild beim Einmessen eines Tags mit Bezugskanten.

Liest nur csv/tag_einmessen_*.csv. Das Foto selbst ist Rohdatum und lässt sich nicht als CSV ablegen: Sein Pfad
steht in csv/tag_einmessen_quellen.csv und wird vor dem Zeichnen per sha256 geprüft. Alle eingezeichneten
Elemente kommen aus csv/tag_einmessen_geometrie.csv.

Gegenüber der Debug-Ansicht im Betrieb (tagloc.reference_overlay) bewusst reduziert: keine Maske,
keine Kantenpunkte (sie liegen mit < 0,5 px Restfehler auf der Geraden und würden sie verdecken), keine Messwerte
im Bild. Gezeigt werden Tag-Rahmen, Suchbereich, erwartete Kante (Startwert) und gefundene Gerade (RANSAC).
Ausschnitt symmetrisch um die Tag-Mitte.
"""
import argparse
import csv
import hashlib
import os
from collections import defaultdict
from pathlib import Path

import matplotlib.patheffects as pe
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import sys

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
import plotstil as ps  # noqa: E402

CSV = HIER / "csv"
# Bildausschnitt im Rohbild (px): halbe Breite/Höhe um die Tag-Mitte (Höhe durch den oberen Bildrand begrenzt)
HALB_B, HALB_H = 700, 520
F_TAG = ps.FARBEN["LayerEinsKraeftig"]
F_ERWARTET = ps.FARBEN["OrangeKraeftig"]
F_BAND = ps.FARBEN["OrangePastell"]
F_BAND_RAND = ps.FARBEN["OrangeRand"]
F_GEFUNDEN = ps.FARBEN["AchseXKraeftig"]
HALO = [pe.Stroke(linewidth=3.2, foreground="black", alpha=0.55), pe.Normal()]
# Beschriftungen (Rohbild-px, Textanker)
BESCHRIFTUNG = {"Vorderkante": (1480, 925), "Seitenkante": (880, 110)}


def lesen(name):
    with open(CSV / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--daten", default=os.path.expanduser(os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten")))
    a = ap.parse_args()
    import cv2

    quelle = next(q for q in lesen("tag_einmessen_quellen.csv") if q["datei"].endswith(".png"))
    pfad = Path(a.daten) / quelle["datei"]
    assert hashlib.sha256(pfad.read_bytes()).hexdigest() == quelle["sha256"], "Foto weicht von der Quellen-CSV ab"
    bild = cv2.cvtColor(cv2.imread(str(pfad)), cv2.COLOR_BGR2RGB)

    geo = defaultdict(list)
    for z in lesen("tag_einmessen_geometrie.csv"):
        geo[(z["element"], z["kante"])].append((int(z["index"]), float(z["u_px"]), float(z["v_px"])))
    pts = {k: np.array([p[1:] for p in sorted(v)]) for k, v in geo.items()}
    kanten = sorted({k for _, k in pts if k})

    tag = pts[("tag_ecke", "")]
    mu, mv = tag.mean(axis=0)
    l, r = int(round(mu - HALB_B)), int(round(mu + HALB_B))
    o, u = int(round(mv - HALB_H)), int(round(mv + HALB_H))
    assert l >= 0 and o >= 0 and r <= bild.shape[1] and u <= bild.shape[0], (l, r, o, u)
    fig, ax = ps.figur(hoehe_anteil=(u - o) / (r - l) + 0.1)
    ax.imshow(bild[o:u, l:r], extent=(l - 0.5, r - 0.5, u - 0.5, o - 0.5), interpolation="antialiased")

    ax.plot(*np.vstack([tag, tag[:1]]).T, color=F_TAG, lw=1.6, path_effects=HALO)
    for k in kanten:
        b = pts[("suchband", k)]
        ax.fill(*b.T, facecolor=F_BAND, alpha=0.45, edgecolor="none", zorder=1)
        ax.fill(*b.T, facecolor="none", edgecolor=F_BAND_RAND, lw=0.7, zorder=1)
        e = pts[("erwartet", k)]
        ax.plot(*np.array([e[0], e[-1]]).T, color=F_ERWARTET, lw=1.4, ls=(0, (4, 2.5)), path_effects=HALO)
        g = pts[("gefunden", k)]
        ax.plot(*g.T, color=F_GEFUNDEN, lw=1.8, zorder=4, path_effects=HALO)
        if k in BESCHRIFTUNG:
            ax.text(*BESCHRIFTUNG[k], k, ha="center", va="center", fontsize=10,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="none", alpha=0.85))

    ax.set_xlim(l - 0.5, r - 0.5)
    ax.set_ylim(u - 0.5, o - 0.5)
    ax.set_axis_off()
    legende = [
        Line2D([], [], color=F_TAG, lw=1.6, label="erkannter Tag"),
        Patch(facecolor=F_BAND, alpha=0.8, edgecolor=F_BAND_RAND, lw=0.7, label="Suchbereich"),
        Line2D([], [], color=F_ERWARTET, lw=1.4, ls=(0, (4, 2.5)), label="erwartete Kante"),
        Line2D([], [], color=F_GEFUNDEN, lw=1.8, label="gefundene Kante (RANSAC)"),
    ]
    fig.legend(handles=legende, loc="outside lower center", ncols=2, handlelength=1.8, columnspacing=2.0)
    ps.speichern(fig, HIER / "abbildungen", "tag_einmessen_aufnahme")


if __name__ == "__main__":
    main()
