"""Abbildung zum Kinematik-Test: Abweichung der Brettlage in der Roboterbasis je Gelenkstellung zur Referenzstellung 1.
Liest nur csv/kinematik_stellungen.csv.
"""
import csv
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import KOMP_FARBE, KOMP_RAND, figur, speichern  # noqa: E402

OUT = HIER / "abbildungen"


def main():
    rows = [r for r in csv.DictReader(open(HIER / "csv" / "kinematik_stellungen.csv", encoding="utf-8")) if r["stellung"] != "1"]
    x = np.arange(len(rows))
    b = 0.25
    serien = [("dx_mm", r"$\Delta x$", "AchseX"), ("dy_mm", r"$\Delta y$", "AchseY"), ("dz_mm", r"$\Delta z$", "Backend")]
    fig, ax = figur(hoehe_anteil=0.62)
    for i, (k, name, farbe) in enumerate(serien):
        ax.bar(x + (i - 1) * b, [float(r[k]) for r in rows], b, color=KOMP_FARBE[farbe], edgecolor=KOMP_RAND[farbe],
               linewidth=0.8, label=name, zorder=3)
    ax.axhline(0, color="#999999", linewidth=0.8, zorder=2)
    ax.set_xticks(x, [r["stellung"] for r in rows])
    ax.set_xlabel("Gelenkstellung")
    ax.set_ylabel("Abweichung zur Referenzstellung in mm")
    ax.legend(frameon=True, loc="upper left", ncols=3).get_frame().set_edgecolor("#999999")
    w = [float(r[k]) for r in rows for k, _, _ in serien]
    ax.set_ylim(min(w) * 1.15, max(w) * 1.3)
    speichern(fig, OUT, "kinematik")


if __name__ == "__main__":
    main()
