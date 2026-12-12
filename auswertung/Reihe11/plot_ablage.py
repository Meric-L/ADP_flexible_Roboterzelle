"""Ablagefehler der Use-Case-Reihe 11 im Blatt-KS (Teil 2 der Auswertung) und Raumskizze.

Liest nur csv/reihe11_ablage.csv (dx/dy/dtheta/r aus messung.*, Blatt-KS, nie gedreht) und csv/reihe11_raum.csv.
Schreibt abbildungen/ablage.pdf, drehung.pdf, raumskizze.pdf und tabellen/ablage.tex.
Kennzahlen nach ISO 5725, x und y getrennt: Richtigkeit = Mittel mit 95-%-KI (t-Verteilung, Halbbreite t*s/sqrt(n)),
Praezision = Stichproben-Std (ddof=1), Genauigkeit = RMS zum Soll (Soll = 0).
Zeile "gesamt" je Layer: Mittel und RMS ueber alle Einzelversuche, KI mit n-1 Freiheitsgraden,
Praezision = gepoolte Std innerhalb der Posen (Freiheitsgrad-gewichtet).
A3 (3 mm) ist ein 95-%-Radius: Tabelle zeigt je Zeile "im 3-mm-Kreis" (k/n mit r <= 3 mm) und je Layer R95 (empirisch/Modell) aus
csv/reihe11_r95.csv (erzeugt von auswerten_r95.py). Die +-3-mm-Linien in ablage.pdf gelten je Achse, das Kriterium ist radial.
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
ZIEL_MM = 3.0  # Anforderung A3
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
        h.append(Line2D([], [], color=KOMP_FARBE["Backend"], ls="--", lw=0.9, label="±3 mm (A3)"))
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
    """Thesis-Tabelle (Wunsch Meric 12.12.2026): je Pose Layer 1 und 2 nebeneinander, Versatz mu_x/mu_y (Richtigkeit),
    eine Streuung s = sqrt((s_x^2 + s_y^2)/2) (Praezision, ddof=1) und Ablagen im 3-mm-Kreis (k/n);
    Zeile gesamt mit gepoolter Streuung, darunter R95 empirisch und R95 nur Streuung aus csv/reihe11_r95.csv.
    KI, RMS, mittleres r, Verdrehung und R95-Modell nur noch auf der Konsole bzw. in der CSV."""
    def s_gem(sx, sy):
        return np.sqrt((sx ** 2 + sy ** 2) / 2)

    def zellen(x, y, r, sx=None, sy=None):
        if not len(x):
            return "-- & -- & -- & --"
        sx = x.std(ddof=1) if sx is None else sx
        sy = y.std(ddof=1) if sy is None else sy
        return (f"{komma(x.mean())} & {komma(y.mean())} & {komma(s_gem(sx, sy))} & "
                f"{int((r <= ZIEL_MM).sum())}/{len(r)}")

    zeilen = [r"\begin{tabular}{l rrrr rrrr}", r"\toprule",
              r" & \multicolumn{4}{c}{Layer 1} & \multicolumn{4}{c}{Layer 2} \\",
              r"\cmidrule(lr){2-5} \cmidrule(l){6-9}",
              r"Pose & $\mu_x$ & $\mu_y$ & $s$ & im Kreis & $\mu_x$ & $\mu_y$ & $s$ & im Kreis \\",
              r"\midrule"]
    for p in POSEN:
        z = [p]  # ohne Stern (Thesis-Fassung)
        for l in (1, 2):
            z.append(zellen(werte(rows, p, l, "dx_mm"), werte(rows, p, l, "dy_mm"), werte(rows, p, l, "r_mm")))
        zeilen.append(" & ".join(z) + r" \\")
    zeilen.append(r"\midrule")
    z = ["gesamt"]
    for l in (1, 2):
        ps = [p for p in POSEN if len(werte(rows, p, l, "dx_mm"))]
        a = {sp: np.concatenate([werte(rows, p, l, sp) for p in ps]) for sp in ("dx_mm", "dy_mm", "r_mm")}
        z.append(zellen(a["dx_mm"], a["dy_mm"], a["r_mm"], pooled_sd([werte(rows, p, l, "dx_mm") for p in ps]),
                        pooled_sd([werte(rows, p, l, "dy_mm") for p in ps])))
    zeilen.append(" & ".join(z) + r" \\")
    r95 = {int(r["layer"]): r for r in lesen(CSV / "reihe11_r95.csv")}
    for titel, sp in ((r"$R_{95}$", "r95_empirisch_mm"), (r"$R_{95}$ nur Streuung", "r95_nur_streuung_mm")):
        zeilen.append(f"{titel} & \\multicolumn{{4}}{{c}}{{{komma(float(r95[1][sp]))}}} & "
                      f"\\multicolumn{{4}}{{c}}{{{komma(float(r95[2][sp]))}}} \\\\")
    zeilen.append(r"\bottomrule")
    zeilen.append(r"\end{tabular}")
    (HIER / "tabellen").mkdir(exist_ok=True)
    (HIER / "tabellen/ablage.tex").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    # Konsolenkennzahlen
    for l in (1, 2):
        ps = [p for p in POSEN if len(werte(rows, p, l, "dx_mm"))]
        for sp in ("dx_mm", "dy_mm"):
            d = np.concatenate([werte(rows, p, l, sp) for p in ps])
            k = kz(d, pooled_sd([werte(rows, p, l, sp) for p in ps]))
            print(f"L{l} {sp}: n={k['n']} mu={k['mu']:.2f}+-{k['ki']:.2f} sigma={k['sigma']:.2f} rms={k['rms']:.2f}")
        for p in ps:
            kx, ky = kz(werte(rows, p, l, "dx_mm")), kz(werte(rows, p, l, "dy_mm"))
            r = werte(rows, p, l, "r_mm")
            print(f"  L{l} pose {p}: im 3-mm-Kreis {int((r <= ZIEL_MM).sum())}/{len(r)}  mittl. r {r.mean():.1f}")
    for r95 in lesen(CSV / "reihe11_r95.csv"):
        print(f"L{r95['layer']} A3 (95-%-Radius): R95 emp {r95['r95_empirisch_mm']} mm, Modell {r95['r95_modell_mm']} mm, "
              f"im Kreis {r95['n_im_kreis']}/{r95['n']}")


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
        ax.text(c[0], c[1], ", ".join(g["n"]), ha="center", va="center", fontsize=9, zorder=4,
                bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.8))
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
