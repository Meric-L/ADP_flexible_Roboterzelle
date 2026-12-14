"""Abbildung Anhang G (fig:tag-einmessen-aufnahme): Handkamerabild beim Einmessen eines Tags mit Bezugskanten.

Liest nur csv/tag_einmessen_*.csv. Das Foto selbst ist Rohdatum und lässt sich nicht als CSV ablegen: Sein Pfad
steht in csv/tag_einmessen_quellen.csv und wird vor dem Zeichnen per sha256 geprüft. Alle eingezeichneten
Elemente kommen aus csv/tag_einmessen_geometrie.csv.

Oben das Gesamtbild (Ausschnitt um die Tag-Mitte), unten die beiden Suchstreifen vergrößert.
Angelehnt an die Debug-Ansicht im Betrieb (tagloc.reference_overlay), aber ausgedünnt: Tag-Rahmen, Suchstreifen,
erwartete Kante (Startwert), Kandidatenpunkte (jeder KANDIDAT_SCHRITT-te), verworfene RANSAC-Hypothesen als
Ausgleichsgeraden und die gewählte Hypothese. Keine Maske, keine Messwerte im Bild.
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
from matplotlib.patches import Patch, Rectangle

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
F_KANDIDAT = ps.FARBEN["RoboterKraeftig"]
F_VERWORFEN = ps.FARBEN["AchseYKraeftig"]
KANDIDAT_SCHRITT = 2
F_GEFUNDEN = ps.FARBEN["AchseXKraeftig"]
HALO = [pe.Stroke(linewidth=3.2, foreground="black", alpha=0.55), pe.Normal()]
# Vergrößerte Ausschnitte (Rohbild-px: links, rechts, oben, unten) und Breite des Gesamtbilds (Anteil Textbreite)
ZOOM = {"Seitenkante": (620, 820, 0, 270), "Vorderkante": (1330, 1688, 710, 915)}
OBEN_BREITE = 0.62


def zeichnen(ax, bild, pts, kanten, fenster, uebersicht):
    """Zeichnet Ausschnitt `fenster` (l, r, o, u in Rohbild-px) mit allen Elementen."""
    l, r, o, u = fenster
    ax.imshow(bild[o:u, l:r], extent=(l - 0.5, r - 0.5, u - 0.5, o - 0.5), interpolation="antialiased")
    tag = pts[("tag_ecke", "")]
    ax.plot(*np.vstack([tag, tag[:1]]).T, color=F_TAG, lw=1.6, path_effects=HALO)
    for k in kanten:
        b = pts[("suchband", k)]
        ax.fill(*b.T, facecolor=F_BAND, alpha=0.35, edgecolor="none", zorder=1)
        ax.fill(*b.T, facecolor="none", edgecolor=F_BAND_RAND, lw=0.7, zorder=1)
        e = pts[("erwartet", k)]
        ax.plot(*np.array([e[0], e[-1]]).T, color=F_ERWARTET, lw=1.4, ls=(0, (4, 2.5)), path_effects=HALO, zorder=2)
        if not uebersicht:
            c = pts[("kandidat", k)][::KANDIDAT_SCHRITT]
            ax.scatter(*c.T, s=6, color=F_KANDIDAT, edgecolors="white", linewidths=0.3, zorder=5)
        for (el, kk), v in pts.items():
            if kk == k and el.startswith("verworfen"):
                ax.plot(*v.T, color=F_VERWORFEN, lw=1.2 if not uebersicht else 0.8, zorder=3, path_effects=HALO)
        g = pts[("gefunden", k)]
        ax.plot(*g.T, color=F_GEFUNDEN, lw=1.8 if not uebersicht else 1.2, zorder=4, path_effects=HALO)
    ax.set_xlim(l - 0.5, r - 0.5)
    ax.set_ylim(u - 0.5, o - 0.5)
    ax.set_axis_off()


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

    # Höhen so wählen, dass alle Bilder unverzerrt sind: unten beide Vergrößerungen gleich hoch über die volle Breite
    seiten = [(rr - ll) / (uu - oo) for ll, rr, oo, uu in ZOOM.values()]
    h_unten = 1.0 / (sum(seiten) + 0.04)
    h_oben = OBEN_BREITE * (u - o) / (r - l)
    fig = ps.plt.figure(figsize=(ps.TEXTBREITE_IN, ps.TEXTBREITE_IN * (h_oben + h_unten + 0.16)), layout="constrained")
    gs = fig.add_gridspec(2, len(ZOOM), height_ratios=[h_oben, h_unten], width_ratios=seiten)
    ax = fig.add_subplot(gs[0, :])
    zeichnen(ax, bild, pts, kanten, (l, r, o, u), uebersicht=True)
    for (name, (ll, rr, oo, uu)) in ZOOM.items():
        ax.add_patch(Rectangle((ll, oo), rr - ll, uu - oo, fill=False, ec="white", lw=1.0, ls="-", zorder=6))
        ax.text(ll + 8, oo + 8, name, ha="left", va="top", fontsize=9, zorder=7,
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    for i, (name, fenster) in enumerate(ZOOM.items()):
        az = fig.add_subplot(gs[1, i])
        zeichnen(az, bild, pts, kanten, fenster, uebersicht=False)
        az.set_title(name, fontsize=10, pad=3)

    legende = [
        Line2D([], [], color=F_TAG, lw=1.6, label="erkannter Tag"),
        Patch(facecolor=F_BAND, alpha=0.8, edgecolor=F_BAND_RAND, lw=0.7, label="Suchbereich"),
        Line2D([], [], color=F_ERWARTET, lw=1.4, ls=(0, (4, 2.5)), label="erwartete Kante"),
        Line2D([], [], color=F_KANDIDAT, marker="o", ms=3, ls="none", label="Kandidatenpunkte"),
        Line2D([], [], color=F_VERWORFEN, lw=1.2, label="verworfene Hypothesen"),
        Line2D([], [], color=F_GEFUNDEN, lw=1.8, label="gewählte Hypothese (Kante)"),
    ]
    fig.legend(handles=legende, loc="outside lower center", ncols=3, handlelength=1.8, columnspacing=1.5)
    ps.speichern(fig, HIER / "abbildungen", "tag_einmessen_aufnahme")


if __name__ == "__main__":
    main()
