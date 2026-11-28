"""Abbildungen und Kennzahlen zu Reihe 10 (Ablagegenauigkeit). Liest nur die CSV aus csv/.

Fehler dx/dy liegen im Blatt-KS (Zielblatt auf dem Tisch) und werden nie gedreht.
Kennzahlen: mu = Mittel (Richtigkeit), sigma = Std (ddof=1, Praezision), ki95 = t95*sigma/sqrt(n),
rms = sqrt(mu^2 + sigma^2*(n-1)/n) (Genauigkeit, entspricht dem RMS der n Werte).
"""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon, Patch

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import (FARBEN, GRAU, LAYER_FARBE, LAYER_NAME, LAYER_RAND, ellipse_2sigma,  # noqa: E402
                      figur, speichern, t95)

CSV = HIER / "csv"
OUT = HIER / "abbildungen"
TAB = HIER / "tabellen"
POSEN = [1, 2, 3, 4, 5, 6]
ACHSEN = ["x", "y"]
ZIEL_MM = 3.0
TISCH_L, TISCH_B = 0.70, 0.35  # Tischflaeche in m (entlang Tisch-x, Tisch-y)


def komma(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def lesen(pfad):
    with open(pfad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def werte(v, pose, lage, layer, spalte):
    return np.array([float(r[spalte]) for r in v
                     if int(r["pose"]) == pose and r["lage"] == lage and int(r["layer"]) == layer])


# ---------------------------------------------------------------- Kennzahlen
def kennzahl(d):
    n = len(d)
    mu, sigma = d.mean(), d.std(ddof=1)
    ki = t95(n) * sigma / np.sqrt(n)
    return dict(n=n, mu=mu, sigma=sigma, ki=ki, signifikant=abs(mu) > ki,
                rms=np.sqrt(mu ** 2 + sigma ** 2 * (n - 1) / n))


def kennzahlen(v):
    """Liste von Zeilen (dict); Schluessel (gruppe, layer, achse) -> Zeile."""
    z = {}
    for layer in (1, 2):
        for ach in ACHSEN:
            sp = f"d{ach}_mm"
            for pose in POSEN:
                k = kennzahl(werte(v, pose, "0grad", layer, sp))
                z[(f"pose_{pose}", layer, ach)] = dict(k, gruppe=f"pose_{pose}", pose=pose, lage="0grad")
            k180 = kennzahl(werte(v, 1, "180grad", layer, sp))
            z[("pose_1_180grad", layer, ach)] = dict(k180, gruppe="pose_1_180grad", pose=1, lage="180grad")
            # Gesamt ueber Posen 1-6 (nur 0grad)
            ks = [z[(f"pose_{p}", layer, ach)] for p in POSEN]
            mus = np.array([k["mu"] for k in ks])
            alle = np.concatenate([werte(v, p, "0grad", layer, sp) for p in POSEN])
            sd = mus.std(ddof=1)
            ki = t95(len(mus)) * sd / np.sqrt(len(mus))
            z[("gesamt", layer, ach)] = dict(
                gruppe="gesamt", pose="", lage="0grad", n=len(alle), mu=mus.mean(),
                sigma=np.sqrt(np.mean([k["sigma"] ** 2 for k in ks])), ki=ki,
                signifikant=abs(mus.mean()) > ki, rms=np.sqrt(np.mean(alle ** 2)), zwischen=sd)
            # 180-Grad-Zerlegung (Pose 1)
            m0, m180 = z[("pose_1", layer, ach)]["mu"], k180["mu"]
            for name, mu in (("180grad_blattfest", (m0 + m180) / 2), ("180grad_weltfest", (m0 - m180) / 2)):
                z[(name, layer, ach)] = dict(gruppe=name, pose=1, lage="", n="", mu=mu, sigma=np.nan,
                                             ki=np.nan, signifikant="", rms=np.nan, zwischen=np.nan)
    return z


def tabelle_schreiben(z):
    TAB.mkdir(exist_ok=True)
    kopf = ["gruppe", "pose", "lage", "layer", "achse", "n", "mu_mm", "sigma_mm", "ki95_mm", "signifikant",
            "rms_mm", "sigma_zwischen_mm"]

    def f(x):
        return "" if (isinstance(x, float) and np.isnan(x)) or x == "" else f"{x:.4f}"

    with open(TAB / "reihe10_kennzahlen.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(kopf)
        for (g, layer, ach), r in z.items():
            sig = "" if r["signifikant"] == "" else str(bool(r["signifikant"]))
            w.writerow([g, r["pose"], r["lage"], layer, ach, r["n"], f(r["mu"]), f(r["sigma"]), f(r["ki"]),
                        sig, f(r["rms"]), f(r.get("zwischen", np.nan))])
    print("geschrieben:", TAB / "reihe10_kennzahlen.csv")


def tabelle_drucken(z):
    for layer in (1, 2):
        for ach in ACHSEN:
            print(f"\n== Layer {layer}, Achse {ach} (mm, Blatt-KS) ==")
            print(f"{'gruppe':<18}{'n':>3}{'mu':>9}{'sigma':>9}{'ki95':>9}{'sig.':>6}{'rms':>9}{'s_zw':>9}")
            for g in [f"pose_{p}" for p in POSEN] + ["pose_1_180grad", "gesamt"]:
                r = z[(g, layer, ach)]
                zw = f"{r['zwischen']:.3f}" if g == "gesamt" else ""
                print(f"{g:<18}{r['n']:>3}{r['mu']:9.3f}{r['sigma']:9.3f}{r['ki']:9.3f}"
                      f"{'ja' if r['signifikant'] else 'nein':>6}{r['rms']:9.3f}{zw:>9}")
    print("\n== 180-Grad-Zerlegung Pose 1 (mm): blattfest = (mu0+mu180)/2, weltfest = (mu0-mu180)/2 ==")
    for layer in (1, 2):
        for ach in ACHSEN:
            print(f"Layer {layer} {ach}: mu0 {z[('pose_1', layer, ach)]['mu']:8.3f}  "
                  f"mu180 {z[('pose_1_180grad', layer, ach)]['mu']:8.3f}  "
                  f"blattfest {z[('180grad_blattfest', layer, ach)]['mu']:8.3f}  "
                  f"weltfest {z[('180grad_weltfest', layer, ach)]['mu']:8.3f}")


# ---------------------------------------------------------------- Hilfen
def layer_legende(fig, extra=(), **kw):
    h = [Patch(facecolor=LAYER_FARBE[l], edgecolor=LAYER_RAND[l], label=LAYER_NAME[l]) for l in (1, 2)]
    fig.legend(handles=h + list(extra), loc="outside upper center", ncols=2 + len(extra), fontsize=8, **kw)


def mittel_mit_ki(ax, x, d, layer, kz, breite=0.0):
    """Einzelwerte (klein, transparent) und Mittel mit +-ki95-Fehlerbalken."""
    ax.scatter(np.full(len(d), x), d, s=9, color=LAYER_FARBE[layer], edgecolor=LAYER_RAND[layer],
               linewidth=0.4, alpha=0.55, zorder=3)
    ax.errorbar([x], [kz["mu"]], yerr=[kz["ki"]], fmt="o", ms=5.5, color=LAYER_FARBE[layer],
                markeredgecolor=LAYER_RAND[layer], ecolor=LAYER_RAND[layer], capsize=3, lw=1.1, zorder=5)


# ---------------------------------------------------------------- Abbildungen
def abb_streuung(v, z):
    fig, axs = figur(0.75, ncols=3, nrows=2, sharex=True, sharey=True)
    grenze = 0
    for layer in (1, 2):
        for p in POSEN:
            dx, dy = werte(v, p, "0grad", layer, "dx_mm"), werte(v, p, "0grad", layer, "dy_mm")
            ex, ey = ellipse_2sigma(dx, dy)
            grenze = max(grenze, np.abs(np.r_[dx, dx.mean() + ex]).max(), np.abs(np.r_[dy, dy.mean() + ey]).max())
    g = np.ceil(grenze / 5) * 5
    for ax, p in zip(axs.flat, POSEN):
        ax.axhline(0, color=GRAU, lw=0.5)
        ax.axvline(0, color=GRAU, lw=0.5)
        for layer in (1, 2):
            dx, dy = werte(v, p, "0grad", layer, "dx_mm"), werte(v, p, "0grad", layer, "dy_mm")
            ax.scatter(dx, dy, s=14, color=LAYER_FARBE[layer], edgecolor=LAYER_RAND[layer], linewidth=0.5,
                       zorder=3)
            ax.plot(dx.mean(), dy.mean(), "x", color=LAYER_RAND[layer], ms=7, mew=1.8, zorder=5)
            ex, ey = ellipse_2sigma(dx, dy)
            ax.plot(dx.mean() + ex, dy.mean() + ey, color=LAYER_RAND[layer], lw=1, ls="--", zorder=4)
        ax.set_title(f"Pose {p}", fontsize=9)
        ax.set_xlim(-g, g)
        ax.set_ylim(-g, g)
        ax.set_aspect("equal")
        ax.tick_params(labelsize=8)
    for ax in axs[:, 0]:
        ax.set_ylabel(r"$\Delta y_\mathrm{Blatt}$ in mm", fontsize=9)
    for ax in axs[-1]:
        ax.set_xlabel(r"$\Delta x_\mathrm{Blatt}$ in mm", fontsize=9)
    extra = [Line2D([], [], marker="x", color=GRAU, ls="", ms=7, mew=1.8, label="Mittelwert"),
             Line2D([], [], color=GRAU, ls="--", lw=1, label="2σ-Ellipse")]
    layer_legende(fig, extra)
    speichern(fig, OUT, "reihe10_streuung_blatt")


def posen_achse(ax, v, z, ach, spalte, ylabel, titel, ziel=True):
    """Einzelwerte und Mittel +-KI je Pose und Layer, rechts Gesamtwert (x=7.2)."""
    if ziel:
        ax.axhspan(-ZIEL_MM, ZIEL_MM, color="#E8E8E8", zorder=0, label=f"Ziel ±{ZIEL_MM:.0f} mm".replace(".", ","))
    ax.axhline(0, color=GRAU, lw=0.6)
    ax.axvline(6.6, color=GRAU, lw=0.5)
    for layer in (1, 2):
        off = -0.15 if layer == 1 else 0.15
        for p in POSEN:
            mittel_mit_ki(ax, p + off, werte(v, p, "0grad", layer, spalte), layer, z[(f"pose_{p}", layer, ach)])
        gz = z[("gesamt", layer, ach)]
        ax.errorbar([7.2 + off], [gz["mu"]], yerr=[gz["ki"]], fmt="D", ms=5.5, color=LAYER_FARBE[layer],
                    markeredgecolor=LAYER_RAND[layer], ecolor=LAYER_RAND[layer], capsize=3, lw=1.1, zorder=5)
    ax.set_xticks(POSEN + [7.2], [str(p) for p in POSEN] + ["gesamt"])
    ax.set_xlim(0.5, 7.9)
    ax.set_ylabel(ylabel)
    ax.set_title(titel, fontsize=10, loc="left")


def abb_fehler(v, z):
    fig, (a, b) = figur(0.8, nrows=2, sharex=True)
    posen_achse(a, v, z, "x", "dx_mm", r"$\Delta x_\mathrm{Blatt}$ in mm", "(a) Fehler in x (Blatt-KS)")
    posen_achse(b, v, z, "y", "dy_mm", r"$\Delta y_\mathrm{Blatt}$ in mm", "(b) Fehler in y (Blatt-KS)")
    b.set_xlabel("Pose")
    extra = [Patch(facecolor="#E8E8E8", label="Ziel ±3 mm")]
    layer_legende(fig, extra)
    speichern(fig, OUT, "reihe10_fehler_x_y")


def abb_kennzahlen(v, z):
    fig, axs = figur(0.8, ncols=2, nrows=2, sharex=True)
    namen = [str(p) for p in POSEN] + ["ges."]
    gruppen = [f"pose_{p}" for p in POSEN] + ["gesamt"]
    x = np.arange(len(gruppen))
    br = 0.38
    for i, ach in enumerate(ACHSEN):
        for j, (feld, titel) in enumerate((("mu", rf"Richtigkeit $|\mu_{ach}|$ in mm"),
                                          ("sigma", rf"Präzision $\sigma_{ach}$ in mm"))):
            ax = axs[i, j]
            top = 0
            for layer in (1, 2):
                rs = [z[(g, layer, ach)] for g in gruppen]
                h = np.array([abs(r[feld]) for r in rs])
                xs = x + (-br / 2 if layer == 1 else br / 2)
                ax.bar(xs, h, br, color=LAYER_FARBE[layer], edgecolor=LAYER_RAND[layer], linewidth=0.8, zorder=3)
                top = max(top, h.max())
                if feld == "mu":
                    for xi, hi, r in zip(xs, h, rs):
                        if r["signifikant"]:
                            ax.text(xi, hi, "*", ha="center", va="bottom", fontsize=11)
            ax.set_ylim(0, top * 1.18)
            ax.set_title(titel, fontsize=10)
            ax.set_xticks(x, namen)
            ax.axvline(5.5, color=GRAU, lw=0.5)
            ax.tick_params(labelsize=9)
    for ax in axs[-1]:
        ax.set_xlabel("Pose")
    extra = [Line2D([], [], marker="$*$", color="k", ls="", ms=7, label=r"signifikant ($|\mu| > \mathrm{KI}_{95}$)")]
    layer_legende(fig, extra)
    speichern(fig, OUT, "reihe10_kennzahlen")


def abb_180(v, z):
    fig, axs = figur(0.55, ncols=2, sharey=False)
    for ax, ach, titel in zip(axs, ACHSEN, ("(a) Fehler in x (Blatt-KS)", "(b) Fehler in y (Blatt-KS)")):
        ax.axhline(0, color=GRAU, lw=0.6)
        sp = f"d{ach}_mm"
        for layer in (1, 2):
            off = -0.08 if layer == 1 else 0.08
            mus = []
            for xk, lage, gr in ((0, "0grad", "pose_1"), (1, "180grad", "pose_1_180grad")):
                kz = z[(gr, layer, ach)]
                mittel_mit_ki(ax, xk + off, werte(v, 1, lage, layer, sp), layer, kz)
                mus.append(kz["mu"])
            ax.plot([off, 1 + off], mus, color=LAYER_RAND[layer], lw=0.8, zorder=4)
        ax.set_xticks([0, 1], ["0 Grad", "180 Grad"])
        ax.set_xlim(-0.5, 1.5)
        ax.set_xlabel("Tischlage")
        ax.set_ylabel(rf"$\Delta {ach}_\mathrm{{Blatt}}$ in mm")
        ax.set_title(titel, fontsize=10, loc="left")
    layer_legende(fig)
    speichern(fig, OUT, "reihe10_180grad")


def abb_winkel(v):
    """dtheta je Pose (Einzelwerte, Mittel +-KI95), rechts gesamt."""
    fig, ax = figur(0.45)
    ax.axhline(0, color=GRAU, lw=0.6)
    ax.axvline(6.6, color=GRAU, lw=0.5)
    for layer in (1, 2):
        off = -0.15 if layer == 1 else 0.15
        mus = []
        for p in POSEN:
            d = werte(v, p, "0grad", layer, "dtheta_deg")
            mittel_mit_ki(ax, p + off, d, layer, kennzahl(d))
            mus.append(d.mean())
        mus = np.array(mus)
        ki = t95(6) * mus.std(ddof=1) / np.sqrt(6)
        ax.errorbar([7.2 + off], [mus.mean()], yerr=[ki], fmt="D", ms=5.5, color=LAYER_FARBE[layer],
                    markeredgecolor=LAYER_RAND[layer], ecolor=LAYER_RAND[layer], capsize=3, lw=1.1, zorder=5)
        print(f"dtheta Layer {layer}: Gesamtmittel {mus.mean():.3f} deg, KI95 +-{ki:.3f}")
    ax.set_xticks(POSEN + [7.2], [str(p) for p in POSEN] + ["gesamt"])
    ax.set_xlim(0.5, 7.9)
    ax.set_xlabel("Pose")
    ax.set_ylabel("Δθ in Grad")
    layer_legende(fig)
    speichern(fig, OUT, "reihe10_winkel")


def tischrechteck(x, y, yaw_deg):
    """Konvention: (x, y) ist die Tischursprung-Ecke, die Tischflaeche liegt in +Tisch-x (0,70 m) und
    +Tisch-y (0,35 m); Ecken = Ursprung + R(yaw)*[[0,0],[L,0],[L,B],[0,B]]. Bestaetigt durch gleiche
    Tischmitte von P1 und P1 180 Grad (siehe Konsole)."""
    a = np.radians(yaw_deg)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    ecken = np.array([[0, 0], [TISCH_L, 0], [TISCH_L, TISCH_B], [0, TISCH_B]]) @ R.T + [x, y]
    return ecken, ecken.mean(axis=0)


def abb_karte(v):
    fig, ax = figur(0.62)
    print("\n== Tischmitten (Welt, m; Mittel Layer 2) ==")
    basen = []
    for lage, posen in (("0grad", POSEN), ("180grad", [1])):
        for p in posen:
            sel = [r for r in v if int(r["pose"]) == p and r["lage"] == lage and int(r["layer"]) == 2]
            x, y, yaw = (np.mean([float(r[k]) for r in sel]) for k in ("tisch_x_m", "tisch_y_m", "tisch_yaw_deg"))
            ecken, mitte = tischrechteck(x, y, yaw)
            name = f"P{p}" if lage == "0grad" else f"P{p} 180 Grad"
            print(f"{name:<8} Ursprung ({x:.3f}, {y:.3f}) yaw {yaw:7.2f}  Mitte ({mitte[0]:.3f}, {mitte[1]:.3f})")
            ax.add_patch(Polygon(ecken, closed=True, facecolor=FARBEN["BackendPastell"], edgecolor=GRAU,
                                 lw=1, ls="-" if lage == "0grad" else "--", alpha=0.9, zorder=2))
            ax.annotate(name, mitte, ha="center", va="center", fontsize=7,
                        zorder=4, xytext=(0, {"P1": 9, "P1 180 Grad": -9}.get(name, 0)), textcoords="offset points")
            ax.plot(x, y, ".", color=GRAU, ms=3, zorder=3)
            basen += [(float(r["basis_x_m"]), float(r["basis_y_m"])) for r in v
                      if int(r["pose"]) == p and r["lage"] == lage]
    b = np.array(basen)
    print(f"Roboterbasis: Mittel ({b[:, 0].mean():.3f}, {b[:, 1].mean():.3f}), "
          f"Spannweite x {np.ptp(b[:, 0]) * 1000:.0f} mm, y {np.ptp(b[:, 1]) * 1000:.0f} mm")
    ax.plot(b[:, 0].mean(), b[:, 1].mean(), "o", color=FARBEN["RoboterKraeftig"], mec=FARBEN["RoboterRand"],
            ms=9, zorder=5, label="Roboterbasis")
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.margins(0.1)
    ax.set_xlabel("x in m")
    ax.set_ylabel("y in m")
    ax.legend(handles=[Patch(facecolor=FARBEN["BackendPastell"], edgecolor=GRAU, label="Tisch (0,70 m × 0,35 m)"),
                       Line2D([], [], marker="o", color=FARBEN["RoboterKraeftig"], mec=FARBEN["RoboterRand"],
                              ls="", ms=8, label="Roboterbasis")],
              loc="best", fontsize=9)
    speichern(fig, OUT, "reihe10_posen_karte")


def main():
    v = lesen(CSV / "reihe10_versuche.csv")
    z = kennzahlen(v)
    tabelle_schreiben(z)
    tabelle_drucken(z)
    abb_streuung(v, z)
    abb_fehler(v, z)
    abb_kennzahlen(v, z)
    abb_180(v, z)
    abb_winkel(v)
    abb_karte(v)


if __name__ == "__main__":
    main()
