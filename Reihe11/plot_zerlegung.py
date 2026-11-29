"""Zerlegung des Layer-2-Ablagefehlers je Pose: Vektorkette Lokalisierung L -> Ausfuehrung A -> Ablagefehler e (Blatt-KS).

Liest nur csv/reihe11_zerlegung.csv. Schreibt abbildungen/zerlegung.pdf. Mittel je Pose nur im Terminal.
"""
import csv
import sys
from pathlib import Path

import numpy as np
from matplotlib.lines import Line2D

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import GRAU, KOMP_FARBE, LAYER_FARBE, LAYER_RAND, figur, speichern  # noqa: E402

POSEN = ["1", "2", "3a", "3b", "4", "5", "6", "7"]
LIM = 18


def lesen():
    with open(HIER / "csv/reihe11_zerlegung.csv", newline="", encoding="utf-8") as f:
        return [{k: (v if k == "pose" else float(v)) for k, v in r.items()} for r in csv.DictReader(f)]


def pfeil(ax, a, b, farbe, z):
    ax.annotate("", xy=b, xytext=a, zorder=z,
                arrowprops=dict(arrowstyle="-|>,head_width=0.2,head_length=0.4", mutation_scale=7, color=farbe, lw=1.3, shrinkA=0, shrinkB=0))


def main():
    rows = lesen()
    fig, axs = figur(0.58, ncols=4, nrows=2)
    t = np.linspace(0, 2 * np.pi, 200)
    print("Pose  n |  e (x, y) |e| | L (x, y) |L| | A (x, y) |A|   in mm")
    for ax, p in zip(axs.ravel(), POSEN):
        r = [x for x in rows if x["pose"] == p]
        e = np.array([[x["ex"], x["ey"]] for x in r])
        L = np.array([[x["Lx"], x["Ly"]] for x in r]).mean(0)
        me = e.mean(0)
        A = np.array([[x["Ax"], x["Ay"]] for x in r]).mean(0)
        ax.plot(3 * np.cos(t), 3 * np.sin(t), color=GRAU, lw=0.5, zorder=1)
        ax.plot([0], [0], marker="+", color="black", ms=7, mew=0.8, zorder=2)
        ax.scatter(e[:, 0], e[:, 1], s=7, color=GRAU, alpha=0.45, linewidths=0, zorder=3)
        pfeil(ax, (0, 0), L, LAYER_FARBE[2], 4)
        pfeil(ax, L, me, KOMP_FARBE["Frontend"], 5)
        ax.scatter([me[0]], [me[1]], s=16, color="black", zorder=6)
        ax.set_xlim(-LIM, LIM)
        ax.set_ylim(-LIM, LIM)
        ax.set_aspect("equal")
        ax.set_title(f"Pose {p}", fontsize=9)
        ax.tick_params(labelsize=7)
        print(f"{p:>3} {len(r):2d} | ({me[0]:6.2f}, {me[1]:6.2f}) {np.hypot(*me):5.2f} | ({L[0]:6.2f}, {L[1]:6.2f}) {np.hypot(*L):5.2f}"
              f" | ({A[0]:6.2f}, {A[1]:6.2f}) {np.hypot(*A):5.2f}")
    for ax in axs[0]:
        ax.set_xticklabels([])
    for ax in axs[:, 1:].ravel():
        ax.set_yticklabels([])
    for ax in axs[1]:
        ax.set_xlabel("Δx in mm", fontsize=9)
    for ax in axs[:, 0]:
        ax.set_ylabel("Δy in mm", fontsize=9)
    h = [Line2D([], [], color=LAYER_FARBE[2], lw=1.4, label="Lokalisierung L"),
         Line2D([], [], color=KOMP_FARBE["Frontend"], lw=1.4, label="Ausführung A"),
         Line2D([], [], marker="o", ls="", color="black", ms=4, label="Ablagefehler e (Mittel)"),
         Line2D([], [], marker="o", ls="", color=GRAU, alpha=0.45, ms=3, label="Einzelversuche"),
         Line2D([], [], color=GRAU, lw=0.5, label="3-mm-Kreis (A3)")]
    fig.legend(handles=h, frameon=False, loc="outside lower center", ncols=5, fontsize=7.5, columnspacing=0.8, handlelength=1.2, handletextpad=0.4)
    speichern(fig, HIER / "abbildungen", "zerlegung")
    return fig


if __name__ == "__main__":
    f = main()
    import os
    v = os.environ.get("VORSCHAU")
    if v:
        f.savefig(v, dpi=200)
