"""Abbildung zur Roboter-Wiederholgenauigkeit (Auto-Zyklen). Liest nur csv/roboter_bilder.csv.

Je Zyklus (Burst-Mittel) die Abweichung vom Mittel aller Zyklen in der Draufsicht, Kamera (x/y der Brettebene)
und Flansch (x/y der Roboterbasis) in einem Panel; gestrichelter Kreis = RP (ISO 9283) um den eigenen Mittelpunkt.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
sys.path.insert(0, str(HIER))
from plotstil import KOMP_FARBE, KOMP_RAND, LAYER_FARBE, LAYER_RAND, figur, speichern  # noqa: E402
import roboter_kern as kern  # noqa: E402

OUT = HIER / "abbildungen"
UM = 1000.0  # mm -> um


def komma(x, n=0):
    return f"{x:.{n}f}".replace(".", ",")


def main():
    s = kern.serie(kern.lesen(), "auto")
    kam = (np.array([c for c, _ in s["zyklen"]]) - s["kam"]["mean"]) * UM
    fl = (np.array([f[:2] for _, f in s["zyklen"]]) - s["fl"]["mean"][:2]) * UM
    sa = [(kam, "Kamera", LAYER_FARBE[2], LAYER_RAND[2], "o", s["kam"]["rp"] * UM, "2D"),
          (fl, "Flansch", KOMP_FARBE["Roboter"], KOMP_RAND["Roboter"], "s", s["fl"]["rp"] * UM, "3D")]

    fig, ax = figur(hoehe_anteil=0.62)
    for pkt, name, fc, ec, mk, r, dim in sa:
        ax.scatter(pkt[:, 0], pkt[:, 1], marker=mk, s=34, facecolor=fc, edgecolor=ec, linewidth=0.8, zorder=3,
                   label=f"{name} ($n={s['n']}$ Zyklen), RP {dim} = {komma(r)} µm")
        ax.add_patch(Circle((0, 0), r, fill=False, edgecolor=ec, linestyle="--", linewidth=1.3, zorder=2))
    lim = 1.15 * max(sa[0][5], sa[1][5], np.abs(kam).max(), np.abs(fl).max())
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axhline(0, color="#999999", linewidth=0.6, zorder=1)
    ax.axvline(0, color="#999999", linewidth=0.6, zorder=1)
    ax.set_xlabel("Abweichung in x in µm")
    ax.set_ylabel("Abweichung in y in µm")
    ax.legend(frameon=True, loc="upper left", fontsize=9, borderpad=0.5).get_frame().set_edgecolor("#999999")
    speichern(fig, OUT, "wiederholgenauigkeit")


if __name__ == "__main__":
    main()
