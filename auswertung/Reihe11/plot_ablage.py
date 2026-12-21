"""Ablagefehler der Use-Case-Reihe 11 im Blatt-KS (Teil 2 der Auswertung) und Raumskizze.

Liest nur csv/reihe11_ablage.csv (dx/dy/dtheta/r aus messung.*, Blatt-KS, nie gedreht) und csv/reihe11_raum.csv.
Schreibt abbildungen/ablage.pdf, drehung.pdf, raumskizze.pdf und tabellen/ablage.tex.
Kennzahlen nach ISO 5725, x und y getrennt: Richtigkeit = Mittel mit 95-%-KI (t-Verteilung, Halbbreite t*s/sqrt(n)),
Praezision = Stichproben-Std (ddof=1), Genauigkeit = RMS zum Soll (Soll = 0).
Zeile "gesamt" je Layer: Mittel und RMS ueber alle Einzelversuche, KI mit n-1 Freiheitsgraden,
Praezision = gepoolte Std innerhalb der Posen (Freiheitsgrad-gewichtet).
WF3 (5 mm) und FF9 (10 mm) als Kreis nach ISO 9283 (AP + RP, seit 21.12.2026; vorher 95-%-Radius): Tabelle aus
csv/reihe11_iso9283.csv (erzeugt von auswerten_iso9283.py), Pose 4 nicht gewertet. Die +-5-mm-Linien in ablage.pdf gelten je Achse.
"""
import csv
import sys
from pathlib import Path

import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon, Rectangle

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import (GRAU, KOMP_FARBE, KOMP_RAND, LAYER_FARBE, LAYER_NAME, LAYER_PASTELL, LAYER_RAND,  # noqa: E402
                      figur, speichern)

CSV = HIER / "csv"
POSEN = ["1", "2", "3a", "3b", "4", "5", "6", "7"]
ZIEL_MM = 5.0  # Wunschforderung WF3 (Kap. 3, Fehlerbudget sqrt(10^2 - 8,51^2))
SONDER = {"1": "1$^{*}$", "2": "2$^{*}$"}  # 180-Grad-Test


def lesen(pfad):
    with open(pfad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def werte(rows, pose, layer, sp):
    return np.array([float(r[sp]) for r in rows if r["pose_label"] == pose and int(r["layer"]) == layer])


def kz(d, sd=None):
    n = len(d)
    mu = d.mean()
    s = d.std(ddof=1) if sd is None else sd
    ki = stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
    return dict(n=n, mu=mu, ki=ki, sigma=s, rms=np.sqrt(np.mean(d ** 2)))


def pooled_sd(gruppen):
    fg = sum(len(g) - 1 for g in gruppen)
    return np.sqrt(sum(((g - g.mean()) ** 2).sum() for g in gruppen) / fg)


def punkte(ax, x, d, layer):
    ax.scatter(np.full(len(d), x), d, s=9, color=LAYER_FARBE[layer], edgecolor=LAYER_RAND[layer], linewidth=0.4,
               alpha=0.6, zorder=3)
    k = kz(d)
    ax.errorbar([x], [k["mu"]], yerr=[k["ki"]], fmt="o", ms=5.5, color=LAYER_FARBE[layer],
                markeredgecolor=LAYER_RAND[layer], ecolor=LAYER_RAND[layer], capsize=3, lw=1.1, zorder=5)


def panel(ax, rows, sp, ylabel, ziel=True):
    ax.axhline(0, color=GRAU, lw=0.6, zorder=1)
    if ziel:
        for s in (-ZIEL_MM, ZIEL_MM):
            ax.axhline(s, color=KOMP_FARBE["Backend"], lw=0.9, ls="--", zorder=1)
    for layer in (1, 2):
        for i, p in enumerate(POSEN, 1):
            d = werte(rows, p, layer, sp)
            if len(d):
                punkte(ax, i + (-0.17 if layer == 1 else 0.17), d, layer)
    ax.set_xticks(range(1, len(POSEN) + 1), POSEN)
    ax.set_xlim(0.4, len(POSEN) + 0.6)
    ax.set_xlabel("Pose")
    ax.set_ylabel(ylabel)


def legende(ax, ziel=True, loc="best"):
    h = [Line2D([], [], marker="o", ls="", color=LAYER_FARBE[l], markeredgecolor=LAYER_RAND[l], label=LAYER_NAME[l])
         for l in (1, 2)]
    if ziel:
        h.append(Line2D([], [], color=KOMP_FARBE["Backend"], ls="--", lw=0.9, label="±5 mm (WF3)"))
    ax.legend(handles=h, frameon=True, loc=loc, fontsize=8)


def abb_ablage(rows):
    fig, (a, b) = figur(0.5, ncols=2, sharey=True)
    panel(a, rows, "dx_mm", "Δx im Blatt in mm")
    panel(b, rows, "dy_mm", "Δy im Blatt in mm")
    b.set_ylabel("Δy im Blatt in mm")
    b.tick_params(labelleft=True)
    a.set_title("(a)", loc="left", fontsize=10)
    b.set_title("(b)", loc="left", fontsize=10)
    a.set_ylim(-26, 30)
    legende(b, loc="upper right")
    speichern(fig, HIER / "abbildungen", "ablage")


def abb_drehung(rows):
    fig, ax = figur(0.6, breite_anteil=0.55)
    panel(ax, rows, "dtheta_deg", "Δθ in Grad", ziel=False)
    ax.set_ylim(-3.6, 3.6)
    legende(ax, ziel=False, loc="upper right")
    speichern(fig, HIER / "abbildungen", "drehung")


def komma(x, n=1):
    return "--" if not np.isfinite(x) else f"{x:.{n}f}".replace(".", ",").replace("-", "$-$")


def tabelle(rows):
    """Thesis-Tabelle (Entscheidung Meric 21.12.2026, ersetzt Fassung vom 12.12.): je Pose Layer 1 und 2 nebeneinander,
    Versatz mu_x/mu_y, AP und RP nach ISO 9283 (Kreis um den Sollpunkt) und Ablagen im 5-mm-Kreis (k/n).
    Liest csv/reihe11_iso9283.csv (auswerten_iso9283.py). Pose 4 mit Kreuz markiert und nicht gewertet (Halt vor der
    Gelenkgrenze). Zeile gesamt: AP gemittelt, RP gepoolt, k/n, alles ohne Pose 4; letzte Zeile: Posen mit AP + RP <= 5 mm."""
    iso = {(int(r["layer"]), r["pose"]): r for r in lesen(CSV / "reihe11_iso9283.csv")}

    def zellen(r):
        if r is None:
            return "-- & -- & -- & -- & --"
        return (f"{komma(float(r['mu_x_mm']))} & {komma(float(r['mu_y_mm']))} & {komma(float(r['ap_mm']))} & "
                f"{komma(float(r['rp_mm']))} & {r['n_im_kreis']}/{r['n']}")

    zeilen = [r"\begin{tabular}{l rrrrr rrrrr}", r"\toprule",
              r" & \multicolumn{5}{c}{Layer 1} & \multicolumn{5}{c}{Layer 2} \\",
              r"\cmidrule(lr){2-6} \cmidrule(l){7-11}",
              r"Pose & $\mu_x$ & $\mu_y$ & AP & RP & im Kreis & $\mu_x$ & $\mu_y$ & AP & RP & im Kreis \\",
              r"\midrule"]
    for p in POSEN:
        name = p if all(iso.get((l, p), {}).get("gewertet", "1") == "1" for l in (1, 2)) else p + r"$^{\dagger}$"
        zeilen.append(" & ".join([name] + [zellen(iso.get((l, p))) for l in (1, 2)]) + r" \\")
    zeilen.append(r"\midrule")
    g = {l: iso[(l, "gesamt")] for l in (1, 2)}
    zeilen.append("gesamt & " + " & ".join(
        f"& & {komma(float(g[l]['ap_mm']))} & {komma(float(g[l]['rp_mm']))} & {g[l]['n_im_kreis']}/{g[l]['n']}"
        for l in (1, 2)) + r" \\")
    zeilen.append(r"AP${}+{}$RP $\leq \qty{5}{\milli\metre}$ & " + " & ".join(
        f"\\multicolumn{{5}}{{c}}{{{g[l]['wf3']} von {g[l]['n_posen']} Posen}}" for l in (1, 2)) + r" \\")
    zeilen.append(r"\bottomrule")
    zeilen.append(r"\end{tabular}")
    (HIER / "tabellen").mkdir(exist_ok=True)
    (HIER / "tabellen/ablage.tex").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    for l in (1, 2):
        print(f"L{l}: RP gepoolt {g[l]['rp_mm']} mm, AP Mittel {g[l]['ap_mm']} / max {g[l]['ap_max_mm']} mm, "
              f"groesstes AP+RP {g[l]['ap_plus_rp_mm']} mm, WF3 {g[l]['wf3']}/{g[l]['n_posen']}, FF9 {g[l]['ff9']}/{g[l]['n_posen']}, "
              f"im Kreis {g[l]['n_im_kreis']}/{g[l]['n']}")


def abb_raum(raum, richtungen=True, name="raumskizze"):
    """Draufsicht der Tischlagen; richtungen=False ohne Linien Ablagepunkt/Tag -> Roboterbasis (Fassung der Thesis)."""
    fig, ax = figur(0.8)
    ax.set_aspect("equal")
    beschriftung = []  # (Name, Tischmitte)
    for r in raum:
        x, y = float(r["x_mm"]), float(r["y_mm"])
        if r["typ"] == "tag":
            b = float(r["breite_mm"])
            ax.add_patch(Rectangle((x - b / 2, y - b / 2), b, b, facecolor=KOMP_FARBE["Backend"],
                                   edgecolor=KOMP_RAND["Backend"], lw=0.6, zorder=3))
            dy = 130 if y > 900 else -130
            ax.text(x, y + dy + (0 if dy > 0 else 0), r["name"], ha="center", va="bottom" if dy > 0 else "top",
                    fontsize=8)
        elif r["typ"] == "kamera":
            ax.plot(x, y, "^", ms=8, color=LAYER_FARBE[1], markeredgecolor=LAYER_RAND[1], zorder=5)
            ax.text(x + 70, y, "Deckenkamera", fontsize=8, va="center")
        elif r["typ"] == "roboter":
            ax.plot(x, y, "o", ms=9, color=KOMP_FARBE["Roboter"], markeredgecolor=KOMP_RAND["Roboter"], zorder=5)
            ax.text(x + 70, y, "Roboter", fontsize=8, va="center")
        elif r["typ"] == "tisch":
            w, t, psi = float(r["breite_mm"]), float(r["tiefe_mm"]), np.radians(float(r["yaw_deg"]))
            ecken = np.array([[0, 0], [w, 0], [w, t], [0, t]])
            R = np.array([[np.cos(psi), -np.sin(psi)], [np.sin(psi), np.cos(psi)]])
            p = ecken @ R.T + [x, y]
            ax.add_patch(Polygon(p, closed=True, facecolor=LAYER_PASTELL[2], edgecolor=LAYER_RAND[2], lw=0.9, zorder=2))
            beschriftung.append((r["name"], p.mean(axis=0)))
    # Fast deckungsgleiche Lagen (1/2: 180-Grad-Test, 6/7) eine gemeinsame Beschriftung in der Mitte
    # (Wunsch Meric 12.12.2026: einzelne Nummern lagen uebereinander).
    gruppen = []
    for pose, m in beschriftung:
        g = next((g for g in gruppen if np.linalg.norm(g["m"][0] - m) < 250), None)
        if g:
            g["n"].append(pose); g["m"].append(m)
        else:
            gruppen.append({"n": [pose], "m": [m]})
    for g in gruppen:
        c = np.mean(g["m"], axis=0)
        ax.text(c[0], c[1], ", ".join(g["n"]), ha="center", va="center", fontsize=9, zorder=4)
    rob = next((float(r["x_mm"]), float(r["y_mm"])) for r in raum if r["typ"] == "roboter")
    for r in raum:  # Ablagemittelpunkt (Kreuz) und Modul-Tag 3 (Quadrat) je Lage, Linien zur Roboterbasis
        if not richtungen or r["typ"] not in ("ablageziel", "modultag"):
            continue
        x, y = float(r["x_mm"]), float(r["y_mm"])
        if r["typ"] == "ablageziel":
            ax.plot([x, rob[0]], [y, rob[1]], color=KOMP_RAND["Backend"], lw=0.7, zorder=4)
            ax.plot(x, y, "+", ms=6, mew=1.0, color="black", zorder=6)
        else:
            ax.plot([x, rob[0]], [y, rob[1]], color=KOMP_FARBE["Roboter"], lw=0.7, ls=(0, (5, 2.5)), zorder=4)
            ax.plot(x, y, "s", ms=3.5, color=KOMP_FARBE["Roboter"], markeredgecolor=KOMP_RAND["Roboter"], mew=0.4, zorder=6)
    ax.set_xlabel("x in mm (Welt)")
    ax.set_ylabel("y in mm (Welt)")
    ax.set_xlim(-250, 1850)
    ax.set_ylim(-250, 2250)
    h = [Patch(facecolor=LAYER_PASTELL[2], edgecolor=LAYER_RAND[2], label="Tisch (Layer 2)"),
         Patch(facecolor=KOMP_FARBE["Backend"], edgecolor=KOMP_RAND["Backend"], label="Welt-Tag")]
    h += [Line2D([], [], color=KOMP_RAND["Backend"], lw=0.7, marker="+", mec="black", label="Ablagepunkt → Roboterbasis"),
         Line2D([], [], color=KOMP_FARBE["Roboter"], lw=0.7, ls=(0, (5, 2.5)), marker="s", ms=3.5, label="Tag → Roboterbasis")] if richtungen else []
    ax.legend(handles=h, frameon=True, loc="upper center", ncols=2, fontsize=7)
    speichern(fig, HIER / "abbildungen", name)


def main():
    rows = lesen(CSV / "reihe11_ablage.csv")
    abb_ablage(rows)
    abb_drehung(rows)
    tabelle(rows)
    abb_raum(lesen(CSV / "reihe11_raum.csv"))
    abb_raum(lesen(CSV / "reihe11_raum.csv"), richtungen=False, name="raumskizze_ohne_richtungen")  # Thesis Abb. 5.5


if __name__ == "__main__":
    main()
