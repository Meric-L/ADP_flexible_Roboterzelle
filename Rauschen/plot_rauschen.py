"""Abbildungen zu Bild- und Positionsrauschen. Liest nur die CSVs aus csv/."""
import csv
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import (LAYER_FARBE, LAYER_NAME, LAYER_RAND, GRAU, figur, speichern)  # noqa: E402

CSV = HIER / "csv"
OUT = HIER / "abbildungen"
MIN_PIXEL = 1000


def komma(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def lesen(pfad):
    with open(pfad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def zahl(x):
    return float(x) if x != "" else np.nan


def gepoolt(zeilen, spalte):
    """n_pixel-gewichteter Mittelwert einer Spalte ueber die Gruppen (Posen)."""
    w = np.array([float(r["n_pixel"]) for r in zeilen])
    v = np.array([float(r[spalte]) for r in zeilen])
    return (w * v).sum() / w.sum()


def bildrauschen(pix):
    """Median und 95-%-Quantil der Pixel-Std je Grauwertklasse (RMS waere von wenigen Kantenpixeln dominiert)."""
    fig, ax = figur(0.55)
    marker = {1: "o", 2: "s"}
    print("\n== Bildrauschen (Median der Pixel-Std) ==")
    alle = []
    for layer in (1, 2):
        d = [r for r in pix if int(r["layer"]) == layer]
        ges = [r for r in d if r["grau_von"] == "0" and r["grau_bis"] == "256"]
        med_ges = gepoolt(ges, "sigma_median")
        rms_ges = np.sqrt(gepoolt([dict(r, sigma_rms=float(r["sigma_rms"]) ** 2) for r in ges], "sigma_rms"))
        klassen = {}
        for r in d:
            if int(r["grau_bis"]) - int(r["grau_von"]) == 16 and int(r["n_pixel"]) >= MIN_PIXEL:
                klassen.setdefault(int(r["grau_von"]), []).append(r)
        z = np.array([(von + 8, gepoolt(klassen[von], "sigma_median"), gepoolt(klassen[von], "sigma_p95"),
                       sum(int(r["n_pixel"]) for r in klassen[von])) for von in sorted(klassen)])
        ax.plot(z[:, 0], z[:, 1], marker=marker[layer], color=LAYER_FARBE[layer],
                markeredgecolor=LAYER_RAND[layer], markersize=5, lw=1.5,
                label=f"{LAYER_NAME[layer]}, Median σ = {komma(med_ges)}")
        alle += list(z)
        ax.plot(z[:, 0], z[:, 2], color=LAYER_FARBE[layer], lw=0.9, ls="--")
        print(f"Layer {layer}: Median sigma gesamt = {med_ges:.3f}, RMS gesamt = {rms_ges:.3f} "
              f"(gesaettigt: {ges[0]['n_gesaettigt']} Pixel/Gruppe)")
        for r in z:
            print(f"  Grau {r[0]:5.0f}: Median {r[1]:.3f}  p95 {r[2]:.3f}  n_pixel {int(r[3])}")
    ax.plot([], [], color=GRAU, lw=1.5, label="Median")
    ax.plot([], [], color=GRAU, lw=0.9, ls="--", label="95-%-Quantil")
    ax.set_xlabel("Mittlerer Grauwert")
    ax.set_ylabel("Zeitliches Rauschen σ in Grauwerten")
    ax.set_xlim(0, 256)
    ax.set_ylim(0, 1.5 * max(r[2] for r in alle))
    ax.legend(loc="upper left", ncols=2)
    speichern(fig, OUT, "bildrauschen")



def gruppieren(zeilen, schluessel):
    g = {}
    for r in zeilen:
        g.setdefault(tuple(r[k] for k in schluessel), []).append(r)
    return g


def ecken_sigma(pos):
    """Je Gruppe und Eckmerkmal: sigma_px aus der zeitlichen Std von u und v (>= 5 Bilder)."""
    erg = []
    for (layer, gruppe, merkmal), g in gruppieren([r for r in pos if r["art"] == "ecke"],
                                                  ["layer", "gruppe", "merkmal"]).items():
        if len(g) < 5:
            continue
        su = np.std([zahl(r["u_px"]) for r in g], ddof=1)
        sv = np.std([zahl(r["v_px"]) for r in g], ddof=1)
        erg.append((int(layer), gruppe, merkmal, np.sqrt((su ** 2 + sv ** 2) / 2)))
    return erg


def lage_sigma(pos):
    """sigma_xy in mm: Layer 1 je Tag, Layer 2 je Pose (Pi-Messung)."""
    erg = []
    sel = [r for r in pos if r["art"] in ("tagmitte", "brettmitte")]
    for (layer, gruppe, merkmal), g in gruppieren(sel, ["layer", "gruppe", "merkmal"]).items():
        if len(g) < 5:
            continue
        sx = np.std([zahl(r["x_mm"]) for r in g], ddof=1)
        sy = np.std([zahl(r["y_mm"]) for r in g], ddof=1)
        erg.append((int(layer), gruppe, merkmal, len(g), sx, sy, np.sqrt((sx ** 2 + sy ** 2) / 2)))
    return erg


def positionsrauschen(pos):
    es = ecken_sigma(pos)
    ls = lage_sigma(pos)
    print("\n== Eckenlage (sigma_px je Ecke) ==")
    for layer in (1, 2):
        s = np.array([e[3] for e in es if e[0] == layer])
        print(f"Layer {layer}: n={len(s)}  Median {np.median(s):.4f}  Mittel {s.mean():.4f}  "
              f"Q1 {np.quantile(s, .25):.4f}  Q3 {np.quantile(s, .75):.4f}  min {s.min():.4f}  max {s.max():.4f}")
    print("\n== Position in mm ==")
    print("Hinweis: Layer 2 = Brettmitte des Pi (Mittel ueber ca. 40 Ecken, Massstab 4,4 px/mm); "
          "Layer 1 = Einzel-Tag-PnP in 1,6 bis 2,6 m Abstand.")
    print("layer gruppe merkmal n sx sy sigma_xy")
    for r in ls:
        print(f"{r[0]} {r[1]} {r[2]} {r[3]} {r[4]:.4f} {r[5]:.4f} {r[6]:.4f}")

    fig, (a, b) = figur(0.5, ncols=2)
    daten = [np.array([e[3] for e in es if e[0] == l]) for l in (1, 2)]
    bp = a.boxplot(daten, positions=[1, 2], widths=0.55, patch_artist=True, showfliers=False,
                   medianprops=dict(color="black", lw=1.2), whiskerprops=dict(lw=1), capprops=dict(lw=1))
    for i, l in enumerate((1, 2)):
        bp["boxes"][i].set(facecolor=LAYER_FARBE[l], edgecolor=LAYER_RAND[l], alpha=0.9)
        for k in ("whiskers", "caps"):
            for ln in bp[k][2 * i:2 * i + 2]:
                ln.set_color(LAYER_RAND[l])
    a.set_xticks([1, 2], ["Layer 1", "Layer 2"])
    a.set_ylabel("σ in Pixel")
    if max(d.max() for d in daten) / min(d.min() for d in daten) > 10:
        a.set_yscale("log")
    a.grid(axis="x", visible=False)
    a.set_title("(a) Ecken im Bild", fontsize=10)

    for l in (1, 2):
        d = [r for r in ls if r[0] == l]
        x = np.full(len(d), float(l)) + (np.arange(len(d)) - (len(d) - 1) / 2) * (0.2 if l == 1 else 0.12)
        b.scatter(x, [r[6] for r in d], s=40, color=LAYER_FARBE[l], edgecolor=LAYER_RAND[l], zorder=3)
        if l == 1:
            for xi, r in zip(x, d):
                b.annotate(r[2].replace("tag_", ""), (xi, r[6]), xytext=(0, 6),
                           textcoords="offset points", ha="center", fontsize=8)
    b.set_xticks([1, 2], ["Layer 1", "Layer 2"])
    b.set_xlim(0.5, 2.5)
    b.set_yscale("log")
    b.set_ylabel("σ in mm")
    b.grid(axis="x", visible=False)
    b.set_title("(b) Position", fontsize=10)
    speichern(fig, OUT, "positionsrauschen")


def main():
    pix = lesen(CSV / "rauschen_pixel.csv")
    pos = lesen(CSV / "rauschen_position.csv")
    bildrauschen(pix)
    positionsrauschen(pos)


if __name__ == "__main__":
    main()
