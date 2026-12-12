"""Abbildung zur Roboter-Wiederholgenauigkeit: (a) Auto-Zyklen (csv/roboter_bilder.csv), (b) Hand-Zyklen (csv/roboter_rueckkehr.csv).

Je Zyklus (Burst-Mittel) die Abweichung vom Mittel aller Zyklen in der Draufsicht, Kamera (x/y der Brettebene)
und Flansch (x/y der Roboterbasis) in einem Panel; gestrichelter Kreis = RP (ISO 9283) um den eigenen Mittelpunkt.
Achsen getauscht (Wunsch Meric 12.12.2026): waagerecht y (seitlich zum Arm), senkrecht x (nach vorn, entlang des Arms),
damit die Streuung quer zum Arm auch quer im Bild liegt. Brett-x liegt etwa parallel zu Basis-x (r = 0,89).
"""
import csv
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
CSV_R = HIER / "csv" / "roboter_rueckkehr.csv"
UM = 1000.0  # mm -> um


def komma(x, n=0):
    return f"{x:.{n}f}".replace(".", ",")


def panel(ax, kam, fl, rk, rf, einheit, titel, faktor=1.0):
    """Draufsicht: Kamera (Kreise), Flansch (Quadrate), gestrichelte RP-Kreise; Abweichungen schon in `einheit`."""
    for pkt, name, fc, ec, mk, r in ((kam, "Kamera", LAYER_FARBE[2], LAYER_RAND[2], "o", rk),
                                     (fl, "Flansch", KOMP_FARBE["Roboter"], KOMP_RAND["Roboter"], "s", rf)):
        ax.scatter(pkt[:, 1], pkt[:, 0], marker=mk, s=34, facecolor=fc, edgecolor=ec, linewidth=0.8, zorder=3,
                   label=name)
        ax.add_patch(Circle((0, 0), r, fill=False, edgecolor=ec, linestyle="--", linewidth=1.3, zorder=2))
    lim = 1.15 * max(rk, rf, np.abs(kam).max(), np.abs(fl).max())
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axhline(0, color="#999999", linewidth=0.6, zorder=1)
    ax.axvline(0, color="#999999", linewidth=0.6, zorder=1)
    ax.set_xlabel(f"Abweichung in y (seitlich) in {einheit}")
    ax.set_ylabel(f"Abweichung in x (nach vorn) in {einheit}")
    ax.set_title(titel, fontsize=9.5)


def main():
    s = kern.serie(kern.lesen(), "auto")
    kam = (np.array([c for c, _ in s["zyklen"]]) - s["kam"]["mean"]) * UM
    fl = (np.array([f[:2] for _, f in s["zyklen"]]) - s["fl"]["mean"][:2]) * UM
    with open(CSV_R, newline="", encoding="utf-8") as f:
        h = list(csv.DictReader(f))
    # Beide Panels in µm (Wunsch Meric 09.12.2026), damit (a) und (b) direkt vergleichbar sind.
    hk = np.array([[float(r["kam_dx_mm"]), float(r["kam_dy_mm"])] for r in h]) * UM
    hf = np.array([[float(r["fl_dx_mm"]), float(r["fl_dy_mm"])] for r in h]) * UM

    fig, (a1, a2) = figur(hoehe_anteil=0.5, ncols=2)
    panel(a1, kam, fl, s["kam"]["rp"] * UM, s["fl"]["rp"] * UM, "µm", "(a) gleiche Vorpose")
    panel(a2, hk, hf, float(h[0]["rp_kam_mm"]) * UM, float(h[0]["rp_fl_mm"]) * UM, "µm",
          "(b) verschiedene Vorposen")
    a1.legend(frameon=True, loc="upper left", fontsize=9, borderpad=0.5).get_frame().set_edgecolor("#999999")
    speichern(fig, OUT, "wiederholgenauigkeit")


if __name__ == "__main__":
    main()
