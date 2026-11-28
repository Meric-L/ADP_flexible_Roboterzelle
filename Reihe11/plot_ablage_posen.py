"""Einzelne Ablagen je Tischort (Draufsicht auf das Zielblatt) und Systematik-Test Blatt-KS gegen Roboter-KS.

Liest nur csv/reihe11_ablage.csv (dx/dy im Blatt-KS, rel_yaw_deg = Tisch-Yaw relativ zur Roboterbasis).
Schreibt abbildungen/ablage_posen.pdf, ablage_posen_layer2.pdf und ablage_systematik.pdf. Keine Statistik in den
Posen-Plots; die Mittelwerte je Pose (Systematik) werden nur im Terminal ausgegeben.
Messfakt: Das Blatt-KS ist gegen das Tisch-KS um 180 Grad um z gedreht (BLATT_IN_TISCH_GRAD, s. u.).
Roboter-KS: (dx, dy) erst Blatt -> Tisch (180 Grad), dann um rel_yaw_deg (Yaw von inv(baseInWorld) * Tischpose) gedreht.
"""
import csv
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import (GRAU, KOMP_FARBE, KOMP_RAND, LAYER_FARBE, LAYER_NAME, LAYER_RAND,  # noqa: E402
                      figur, komma_achsen, speichern)

POSEN = ["1", "2", "3a", "3b", "4", "5", "6", "7"]
PANELS = [("Pose 1 und 2 (180-Grad-Test)", ["1", "2"]), ("Pose 3a und 3b", ["3a", "3b"]), ("Pose 4", ["4"]),
          ("Pose 5", ["5"]), ("Pose 6 und 7", ["6", "7"])]
MARKER = ["o", "^"]

# Drehung Tisch-KS -> Blatt-KS um z. GEMESSEN, nicht angenommen: Kamera-x-Gierwinkel im Blatt-KS (solvePnP auf den
# Blattmarkern der Kontrollfotos) minus Kamera-x-Gierwinkel im Tisch-KS (Flanschpose des Roboters * Hand-Auge-X *
# inverse Tischpose) = 179,8 bis 180,0 Grad in allen Layer-2-Versuchen der Reihe 11 (Versuch 41: 10 Grad, ausgeschlossen).
# Ein Vektor v im Blatt-KS ist im Tisch-KS also -v (Drehung um 180 Grad).
BLATT_IN_TISCH_GRAD = 180.0


def blatt_zu_tisch(vx, vy):
    """Vektor aus dem Blatt-KS in das Tisch-KS drehen (um BLATT_IN_TISCH_GRAD; Umkehrung ist identisch)."""
    a = np.radians(BLATT_IN_TISCH_GRAD)
    return np.cos(a) * vx - np.sin(a) * vy, np.sin(a) * vx + np.cos(a) * vy


def tisch_zu_blatt(vx, vy):
    """Vektor aus dem Tisch-KS in das Blatt-KS drehen."""
    a = np.radians(-BLATT_IN_TISCH_GRAD)
    return np.cos(a) * vx - np.sin(a) * vy, np.sin(a) * vx + np.cos(a) * vy
FARBEN8 = [KOMP_FARBE["Frontend"], KOMP_FARBE["Roboter"], KOMP_FARBE["AchseX"], KOMP_FARBE["AchseY"],
           KOMP_FARBE["Backend"], LAYER_FARBE[1], LAYER_FARBE[2], "#222222"]
RAENDER8 = [KOMP_RAND["Frontend"], KOMP_RAND["Roboter"], KOMP_RAND["AchseX"], KOMP_RAND["AchseY"],
            KOMP_RAND["Backend"], LAYER_RAND[1], LAYER_RAND[2], "#000000"]
MARKER8 = ["o", "s", "^", "v", "D", "P", "X", "*"]


def lesen():
    with open(HIER / "csv/reihe11_ablage.csv", newline="", encoding="utf-8") as f:
        return [dict(r, layer=int(r["layer"]), dx=float(r["dx_mm"]), dy=float(r["dy_mm"]), yaw=float(r["rel_yaw_deg"]), dth=float(r["dtheta_deg"]),
                         **{k: float(r[k]) for k in ("tisch_yaw_deg", "basis_x_mm", "basis_y_mm", "ziel_x_mm", "ziel_y_mm",
                                                      "tag_x_mm", "tag_y_mm")})
                for r in csv.DictReader(f)]


def sel(rows, pose, layer):
    return [r for r in rows if r["pose_label"] == pose and r["layer"] == layer]


def blatt(vx, vy, yaw_deg):
    """Weltvektor in das Blatt-KS drehen (Welt -> Tisch um -yaw, dann Tisch -> Blatt)."""
    a = np.radians(yaw_deg)
    return tisch_zu_blatt(np.cos(a) * vx + np.sin(a) * vy, -np.sin(a) * vx + np.cos(a) * vy)


def richtungen(rows, pose, layer):
    """Mittlere Einheitsrichtungen im Blatt-KS: Ablagepunkt -> Roboterbasis und Modul-Tag 3 -> Roboterbasis."""
    r = sel(rows, pose, layer)
    out = []
    for kx, ky in (("ziel_x_mm", "ziel_y_mm"), ("tag_x_mm", "tag_y_mm")):
        v = np.array([blatt(x["basis_x_mm"] - x[kx], x["basis_y_mm"] - x[ky], x["tisch_yaw_deg"]) for x in r])
        v = (v / np.hypot(v[:, 0], v[:, 1])[:, None]).mean(0)
        out.append(v / np.hypot(*v))
    return out


def strahlen(ax, rows, pose, zweite, lim):
    u_ziel, u_tag = richtungen(rows, pose, 2)  # Richtungen aus den Layer-2-Versuchen (Layer 1 weicht nur um wenige Grad ab)
    stil = dict(alpha=0.55, lw=0.9) if zweite else dict(lw=1.0)
    for u, farbe, ls in ((u_ziel, KOMP_RAND["Backend"], (0, (1, 1.5)) if zweite else "-"),
                         (u_tag, KOMP_FARBE["Frontend"], (0, (1, 3)) if zweite else (0, (5, 2.5)))):
        ax.plot([0, 3 * lim * u[0]], [0, 3 * lim * u[1]], color=farbe, ls=ls, zorder=2, **stil)


def systematik_kennzahlen(rows):
    """Mittlerer Fehlervektor je Pose und Layer gegen die Richtung Ablagepunkt -> Roboterbasis (Blatt-KS)."""
    print("Fehler gegen Basisrichtung (Winkel zur Richtung Ablagepunkt->Basis; radial + = von der Basis weg; tangential + = links der Richtung)")
    for layer in (1, 2):
        for p in POSEN:
            r = sel(rows, p, layer)
            if not r:
                continue
            e = np.array([np.mean([x["dx"] for x in r]), np.mean([x["dy"] for x in r])])
            u = richtungen(rows, p, layer)[0]
            ang = np.degrees(np.arctan2(u[0] * e[1] - u[1] * e[0], u @ e))
            print(f"  L{layer} Pose {p:>2} mittl. Drehung {np.mean([x['dth'] for x in r]):6.2f} Grad")
            print(f"  L{layer} Pose {p:>2} n={len(r)}: |e|={np.hypot(*e):5.2f} mm, Winkel {ang:7.1f} Grad, "
                  f"radial {-(u @ e):6.2f} mm, tangential {u[0] * e[1] - u[1] * e[0]:6.2f} mm")


def kreise(ax, kleinste=3.0, nur_ziel=False):
    t = np.linspace(0, 2 * np.pi, 200)
    for rad, ls in ((3, "-"), (10, "--")):
        if nur_ziel and rad != 3:
            continue
        ax.plot(rad * np.cos(t), rad * np.sin(t), color=GRAU, lw=0.5, ls=ls, zorder=1)
    ax.plot([0], [0], marker="+", color="black", ms=9, mew=0.9, zorder=2)


def abb_posen(rows, lim, layer_liste, name, ncols=3):
    fig, axs = figur(0.62, ncols=3, nrows=2)
    axs = axs.ravel()
    for ax, (titel, posen) in zip(axs, PANELS):
        kreise(ax)
        for i, (p, m) in enumerate(zip(posen, MARKER)):
            strahlen(ax, rows, p, i == 1, lim)
            for layer in layer_liste:
                r = sel(rows, p, layer)
                for x in r:  # Strich 3 mm, Drehung dtheta x 10 (positiv = gegen den Uhrzeigersinn)
                    a = np.radians(10 * x["dth"])
                    ax.plot([x["dx"] - 1.5 * np.cos(a), x["dx"] + 1.5 * np.cos(a)],
                            [x["dy"] - 1.5 * np.sin(a), x["dy"] + 1.5 * np.sin(a)], color=LAYER_RAND[layer], lw=0.9, zorder=4)
                ax.scatter([x["dx"] for x in r], [x["dy"] for x in r], marker=m, s=22, color=LAYER_FARBE[layer],
                           edgecolor=LAYER_RAND[layer], linewidth=0.5, alpha=0.85, zorder=3)
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_aspect("equal")
        ax.set_title(titel, fontsize=9)
        ax.tick_params(labelsize=8)
    for ax in axs[:3]:
        ax.set_xlabel("")
    for ax in axs[3:5]:
        ax.set_xlabel("Δx in mm", fontsize=9)
    for ax in (axs[0], axs[3]):
        ax.set_ylabel("Δy in mm", fontsize=9)
    leg = axs[5]
    leg.axis("off")
    h = [Line2D([], [], marker="o", ls="", color=LAYER_FARBE[l], markeredgecolor=LAYER_RAND[l], label=LAYER_NAME[l])
         for l in layer_liste]
    h += [Line2D([], [], marker="o", ls="", color="white", markeredgecolor="black", label="Kreis: erste Pose im Feld"),
          Line2D([], [], marker="^", ls="", color="white", markeredgecolor="black", label="Dreieck: zweite Pose im Feld"),
          Line2D([], [], color=GRAU, lw=0.5, label="3 mm (A3)"),
          Line2D([], [], color=GRAU, lw=0.5, ls="--", label="10 mm (Greiferlimit)"),
          Line2D([], [], marker="+", ls="", color="black", label="Soll"),
          Line2D([], [], color=KOMP_RAND["Backend"], lw=1.0, label="Richtung Ablagepunkt → Roboterbasis"),
          Line2D([], [], color=KOMP_FARBE["Frontend"], lw=1.0, ls=(0, (5, 2.5)), label="Richtung Tag → Roboterbasis"),
          Line2D([], [], color="black", lw=0.9, label="Strich: Drehung Δθ, 10-fach überhöht"),
          Line2D([], [], color=GRAU, lw=0.9, ls=(0, (1, 2)), label="zweite Pose: gepunktet, heller")]
    leg.legend(handles=h, frameon=True, loc="center", fontsize=7.5)
    speichern(fig, HIER / "abbildungen", name)


def abb_systematik(rows):
    l2 = [r for r in rows if r["layer"] == 2]
    fig, axs = figur(0.55, ncols=2, sharey=True)
    pro_pose = {}
    for ax, rahmen in zip(axs, ("blatt", "roboter")):
        kreise(ax, nur_ziel=True)
        for i, p in enumerate(POSEN):
            r = [x for x in l2 if x["pose_label"] == p]
            xs, ys = [], []
            for x in r:
                if rahmen == "blatt":
                    xs.append(x["dx"]); ys.append(x["dy"])
                else:
                    tx, ty = blatt_zu_tisch(x["dx"], x["dy"])
                    a = np.radians(x["yaw"])
                    xs.append(np.cos(a) * tx - np.sin(a) * ty)
                    ys.append(np.sin(a) * tx + np.cos(a) * ty)
            ax.scatter(xs, ys, marker=MARKER8[i], s=20, color=FARBEN8[i], edgecolor=RAENDER8[i], linewidth=0.4,
                       alpha=0.75, zorder=3)
            mx, my = np.mean(xs), np.mean(ys)
            pro_pose.setdefault(p, {})[rahmen] = (mx, my, len(xs))
            ax.scatter([mx], [my], marker=MARKER8[i], s=95, color=FARBEN8[i], edgecolor="black", linewidth=1.1,
                       zorder=5)
        ax.set_aspect("equal")
        ax.set_xlim(-14, 14)
        ax.set_ylim(-14, 14)
        ax.tick_params(labelsize=8)
    axs[0].set_title("(a) im Blatt-KS (wie gemessen)", fontsize=9)
    axs[1].set_title("(b) im Roboter-KS (gedreht)", fontsize=9)
    axs[0].set_xlabel("Δx in mm", fontsize=9); axs[1].set_xlabel("Δx in mm", fontsize=9)
    axs[0].set_ylabel("Δy in mm", fontsize=9)
    axs[1].tick_params(labelleft=True)
    h = [Line2D([], [], marker=MARKER8[i], ls="", color=FARBEN8[i], markeredgecolor=RAENDER8[i], label=f"Pose {p}")
         for i, p in enumerate(POSEN)]
    h += [Line2D([], [], marker="o", ls="", color="white", markeredgecolor="black", markeredgewidth=1.1, ms=9,
                 label="groß: Mittel je Pose"),
          Line2D([], [], color=GRAU, lw=0.5, label="3 mm (A3)")]
    fig.legend(handles=h, frameon=True, loc="outside right center", fontsize=8)
    speichern(fig, HIER / "abbildungen", "ablage_systematik")
    print("Layer 2, Mittel (dx, dy) je Pose in mm: Blatt-KS | Roboter-KS")
    for p in POSEN:
        (a, b, n), (c, d, _) = pro_pose[p]["blatt"], pro_pose[p]["roboter"]
        print(f"  {p:>2} n={n}: ({a:6.2f}, {b:6.2f}) | ({c:6.2f}, {d:6.2f})")
    for rahmen in ("blatt", "roboter"):
        m = np.array([pro_pose[p][rahmen][:2] for p in POSEN])
        print(f"RMS der Posenmittel um Gesamtmittel, {rahmen}: {np.sqrt(((m - m.mean(0)) ** 2).sum(1).mean()):.2f} mm")


def main():
    rows = lesen()
    print("Layer 1 max |d|:", max(max(abs(r["dx"]), abs(r["dy"])) for r in rows if r["layer"] == 1),
          "Layer 2 max |d|:", max(max(abs(r["dx"]), abs(r["dy"])) for r in rows if r["layer"] == 2))
    abb_posen(rows, 28, (1, 2), "ablage_posen")
    abb_posen(rows, 12, (2,), "ablage_posen_layer2")
    abb_systematik(rows)
    systematik_kennzahlen(rows)


if __name__ == "__main__":
    main()
