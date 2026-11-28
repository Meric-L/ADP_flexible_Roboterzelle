"""Modullage (Teil 1 der Use-Case-Auswertung): Streuung der Tischlage in Roboterbasis-Koordinaten je Pose und Layer.

Hauptgroesse: T_Basis_Tisch = inv(baseInWorld) * table.pose (rel_*-Spalten); die Weltrahmen-Streuung (w*) steht nur im CSV.
Pose 3 ist in 3a (Versuche 1-8) und 3b (Versuche 9-10, Tisch angestossen) getrennt.

Liest nur csv/reihe11_lage.csv. Es gehen nur verschiedene Messungen (neue_messung = 1) in die Streuung ein.
Schreibt abbildungen/modullage.pdf, tabellen/modullage.tex und tabellen/modullage_kennzahlen.csv.
sigma = Stichproben-Std (ddof=1); Yaw-Abweichungen werden zum zirkulaeren Mittel auf (-180, 180] gewickelt.
Korrelation Tisch/Basis: Pearson ueber die Abweichungen vom Posenmittel (Layer 1, gleiche Aufnahme);
Zeile "gesamt" poolt die mittelwertfreien Abweichungen aller Posen.
"""
import csv
import math
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import LAYER_FARBE, LAYER_NAME, LAYER_RAND, figur, speichern  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

CSV = HIER / "csv"
POSEN = [(l, l) for l in ("1", "2", "3a", "3b", "4", "5", "6", "7")]


def lesen(pfad):
    with open(pfad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def abw_winkel(w):
    w = np.radians(np.asarray(w, float))
    m = np.arctan2(np.sin(w).mean(), np.cos(w).mean())
    return np.degrees(np.arctan2(np.sin(w - m), np.cos(w - m)))


def abw(v):
    return np.asarray(v, float) - np.mean(v)


def sd(a):
    return float(np.std(a, ddof=1)) if len(a) > 1 else float("nan")


def korr(a, b):
    return float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 else float("nan")


def komma(x, n=1):
    return "--" if not np.isfinite(x) else f"{x:.{n}f}".replace(".", ",").replace("-", "$-$")


def main():
    rows = lesen(CSV / "reihe11_lage.csv")
    erg, pool = [], {"tx": [], "ty": [], "tw": [], "bx": [], "by": [], "bw": []}
    for pose, label in POSEN:
        e = dict(pose=pose, label=label,
                 ordner=next(r["ordner"] for r in rows if r["pose_label"] == pose))
        for layer in (1, 2):
            z = [r for r in rows if r["pose_label"] == pose and int(r["layer"]) == layer and r["neue_messung"] == "1"]
            alle = [r for r in rows if r["pose_label"] == pose and int(r["layer"]) == layer]
            col = lambda k: [float(r[k]) for r in z]
            wx, wy = abw(col("tisch_x_m")) * 1000, abw(col("tisch_y_m")) * 1000
            ww = abw_winkel(col("tisch_yaw_deg"))
            e[f"wsx{layer}"], e[f"wsy{layer}"], e[f"wsw{layer}"] = sd(wx), sd(wy), sd(ww)
            tx, ty = abw(col("rel_x_m")) * 1000, abw(col("rel_y_m")) * 1000
            tw = abw_winkel(col("rel_yaw_deg"))
            e[f"n_ver{layer}"], e[f"n{layer}"] = len(alle), len(z)
            e[f"sx{layer}"], e[f"sy{layer}"], e[f"sw{layer}"] = sd(tx), sd(ty), sd(tw)
            e[f"sr{layer}"] = math.hypot(e[f"sx{layer}"], e[f"sy{layer}"])
            e[f"hebel{layer}"] = float(np.mean(col("hebel_mm")))
            e[f"sw_mm{layer}"] = math.radians(e[f"sw{layer}"]) * e[f"hebel{layer}"]
            if layer == 1 and z:
                tx, ty, tw = wx, wy, ww  # Korrelation Tisch/Basis im Weltrahmen (gleiche Aufnahme)
                bx, by = abw(col("basis_x_m")) * 1000, abw(col("basis_y_m")) * 1000
                bw = abw_winkel(col("basis_yaw_deg"))
                e["bsx"], e["bsy"], e["bsw"] = sd(bx), sd(by), sd(bw)
                e["rx"], e["ry"], e["rw"] = korr(tx, bx), korr(ty, by), korr(tw, bw)
                for k, v in zip(pool, (tx, ty, tw, bx, by, bw)):
                    pool[k] += list(v)
        erg.append(e)
    g = dict(pose="gesamt", label="gesamt", rx=korr(pool["tx"], pool["bx"]), ry=korr(pool["ty"], pool["by"]),
             rw=korr(pool["tw"], pool["bw"]), n1=len(pool["tx"]),
             bsx=sd(pool["bx"]), bsy=sd(pool["by"]), bsw=sd(pool["bw"]))
    # Kovarianz Tisch/Basis (gepoolt) als Kennzahl
    g.update(cxx=float(np.cov(pool["tx"], pool["bx"])[0, 1]), cyy=float(np.cov(pool["ty"], pool["by"])[0, 1]),
             cww=float(np.cov(pool["tw"], pool["bw"])[0, 1]))

    tab = HIER / "tabellen"
    tab.mkdir(exist_ok=True)
    felder = ["pose", "n_ver1", "n1", "sx1", "sy1", "sr1", "sw1", "sw_mm1", "bsx", "bsy", "bsw", "rx", "ry", "rw",
              "n_ver2", "n2", "sx2", "sy2", "sr2", "sw2", "sw_mm2", "wsx1", "wsy1", "wsw1", "wsx2", "wsy2", "wsw2", "hebel1", "hebel2"]
    with open(tab / "modullage_kennzahlen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, felder, extrasaction="ignore")
        w.writeheader()
        w.writerows(erg + [g])

    L = [r"\begin{tabular}{llrrrrrrrrr}", r"\toprule",
         r" & & \multicolumn{4}{c}{Layer 1} & \multicolumn{4}{c}{Layer 2} & Hebel \\",
         r"\cmidrule(lr){3-6}\cmidrule(lr){7-10}",
         r"Pose & Ordner & $n$ & $\sigma_x$ & $\sigma_y$ & $\sigma_\psi$ & $n$ & $\sigma_x$ & $\sigma_y$ & $\sigma_\psi$ & $l$ \\",
         r" & & & [mm] & [mm] & [$^\circ$] & & [mm] & [mm] & [$^\circ$] & [mm] \\", r"\midrule"]
    for e in erg:
        L.append(f"{e['pose']} & \\texttt{{{e['ordner'].replace('_', chr(92)+'_')}}} & {e['n1']} & {komma(e['sx1'])} & {komma(e['sy1'])} & "
                 f"{komma(e['sw1'], 2)} & {e['n2']} & {komma(e['sx2'])} & {komma(e['sy2'])} & {komma(e['sw2'], 2)} & "
                 f"{komma(e['hebel1'], 0)} \\\\")
    L += [r"\bottomrule", r"\end{tabular}", "", r"\medskip", "",
          r"\begin{tabular}{lrrrrrr}", r"\toprule",
          r" & \multicolumn{3}{c}{Basis Layer 1: $\sigma$} & \multicolumn{3}{c}{Korrelation Tisch/Basis $\rho$} \\",
          r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
          r"Pose & $x$ [mm] & $y$ [mm] & $\psi$ [$^\circ$] & $x$ & $y$ & $\psi$ \\", r"\midrule"]
    for e in [e for e in erg if e["n1"]] + [g]:
        if e is g:
            L.append(r"\midrule")
        L.append(f"{e['pose']} & {komma(e['bsx'])} & {komma(e['bsy'])} & "
                 f"{komma(e['bsw'], 2)} & {komma(e['rx'], 2)} & {komma(e['ry'], 2)} & {komma(e['rw'], 2)} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    (tab / "modullage.tex").write_text("\n".join(L) + "\n", encoding="utf-8")

    fig, axs = figur(hoehe_anteil=0.42, ncols=2)
    x = np.arange(len(POSEN))
    bw = 0.38
    for ax, key, yl in ((axs[0], "r", r"$\sigma$ Tischposition in mm"), (axs[1], "w", r"$\sigma$ Gierwinkel in $^\circ$")):
        for layer, off in ((1, -bw / 2), (2, bw / 2)):
            if key == "r":
                v = [e[f"sr{layer}"] for e in erg]
            else:
                v = [e[f"sw{layer}"] for e in erg]
            ax.bar(x + off, v, bw, color=LAYER_FARBE[layer], edgecolor=LAYER_RAND[layer], label=LAYER_NAME[layer])
        ax.set_xticks(x, [l for _, l in POSEN])
        ax.set_xlabel("Pose")
        ax.set_ylim(0, 1.55 * ax.get_ylim()[1])
        ax.set_ylabel(yl)
    axs[0].set_title("(a)", loc="left")
    axs[1].set_title("(b)", loc="left")
    axs[0].legend(frameon=True, loc="upper left")
    speichern(fig, HIER / "abbildungen", "modullage")
    for e in erg:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in e.items()})
    print({k: round(v, 3) if isinstance(v, float) else v for k, v in g.items()})


if __name__ == "__main__":
    main()
