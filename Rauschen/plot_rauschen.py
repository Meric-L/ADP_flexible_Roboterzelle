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
    """Kennwerte der Tagmitte je Gruppe und Tag (>= 5 Bilder): n, sx, sy, sxy, sz, mittleres z,
    mittlerer Reprojektionsfehler, px_pro_mm. Layer 1: ein Eintrag je Tag, Layer 2: je Stellung."""
    erg = []
    sel = [r for r in pos if r["art"] == "tagmitte"]
    for (layer, gruppe, tag), g in gruppieren(sel, ["layer", "gruppe", "tag_id"]).items():
        if len(g) < 5:
            continue
        x, y, z = (np.array([zahl(r[k]) for r in g]) for k in ("x_mm", "y_mm", "z_mm"))
        sx, sy = x.std(ddof=1), y.std(ddof=1)
        erg.append(dict(layer=int(layer), gruppe=gruppe, tag=tag, n=len(g), sx=sx, sy=sy,
                        sxy=np.sqrt((sx ** 2 + sy ** 2) / 2), sz=z.std(ddof=1), z=z.mean(),
                        reproj=np.mean([zahl(r["reproj_px"]) for r in g]),
                        pxmm=np.mean([zahl(r["px_pro_mm"]) for r in g])))
    return erg


def tabelle_drucken(ls):
    print("\n== Position in mm (Tagmitte, Kamerarahmen) ==")
    print("layer gruppe tag n sx sy sigma_xy sz mittleres_z reproj_px px_pro_mm")
    for r in ls:
        print(f"{r['layer']} {r['gruppe']} {r['tag']} {r['n']} {r['sx']:.4f} {r['sy']:.4f} {r['sxy']:.4f} "
              f"{r['sz']:.4f} {r['z']:.0f} {r['reproj']:.3f} {r['pxmm']:.3f}")


def positionsrauschen(pos):
    es = ecken_sigma(pos)
    ls = lage_sigma(pos)
    print("\n== Eckenlage (sigma_px je Ecke) ==")
    for layer in (1, 2):
        s = np.array([e[3] for e in es if e[0] == layer])
        print(f"Layer {layer}: n={len(s)}  Median {np.median(s):.4f}  Mittel {s.mean():.4f}  "
              f"Q1 {np.quantile(s, .25):.4f}  Q3 {np.quantile(s, .75):.4f}  min {s.min():.4f}  max {s.max():.4f}")
    tabelle_drucken(ls)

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
        d = [r for r in ls if r["layer"] == l]
        x = np.full(len(d), float(l)) + (np.arange(len(d)) - (len(d) - 1) / 2) * (0.14 if l == 1 else 0.12)
        b.scatter(x, [r["sxy"] for r in d], s=40, color=LAYER_FARBE[l], edgecolor=LAYER_RAND[l], zorder=3)
        if l == 1:
            for xi, r in zip(x, d):
                b.annotate(r["tag"], (xi, r["sxy"]), xytext=(0, 6),
                           textcoords="offset points", ha="center", fontsize=8)
    b.set_xticks([1, 2], ["Layer 1", "Layer 2"])
    b.set_xlim(0.5, 2.5)
    b.set_yscale("log")
    b.set_ylabel("σ in mm")
    b.grid(axis="x", visible=False)
    b.set_title("(b) Position", fontsize=10)
    speichern(fig, OUT, "positionsrauschen_vergleich")


def ellipse_2sigma(dx, dy, n=100):
    """2σ-Ellipse aus der Stichprobenkovarianz (ddof=1): Halbachsen 2*sqrt(Eigenwerte)."""
    ew, ev = np.linalg.eigh(np.cov(dx, dy, ddof=1))
    t = np.linspace(0, 2 * np.pi, n)
    p = ev @ (2 * np.sqrt(ew)[:, None] * np.array([np.cos(t), np.sin(t)]))
    return p[0], p[1]


def streuungsfiguren(gruppen, layer, einheit, faktor, name, sigma_n, hoehe, gemeinsam=True):
    """Ein Panel je Gruppe: Abweichungen vom Gruppenmittel (x, y) mit 2σ-Ellipse.
    gruppen: Liste (Titel, x, y, z) in mm; faktor rechnet in die Anzeigeeinheit um."""
    daten = []
    for titel, x, y, z in gruppen:
        dx, dy = (x - x.mean()) * faktor, (y - y.mean()) * faktor
        sx, sy = dx.std(ddof=1), dy.std(ddof=1)
        daten.append((titel, dx, dy, sx, sy, np.sqrt((sx ** 2 + sy ** 2) / 2), z.std(ddof=1) * faktor))
    grenzen = [1.6 * np.abs(np.concatenate([d[1], d[2], *ellipse_2sigma(d[1], d[2])])).max() for d in daten]
    if gemeinsam:
        grenzen = [max(grenzen)] * len(daten)
    n = len(daten)
    fig, axs = figur(hoehe, ncols=n, sharex=gemeinsam, sharey=gemeinsam)
    for i, (ax, (titel, dx, dy, sx, sy, sxy, sz), lim) in enumerate(zip(axs, daten, grenzen)):
        ax.scatter(dx, dy, s=10, color=LAYER_FARBE[layer], edgecolor=LAYER_RAND[layer], linewidth=0.5, zorder=3)
        ax.plot(*ellipse_2sigma(dx, dy), color=LAYER_RAND[layer], ls="--", lw=1.0,
                label="2σ-Ellipse" if i == n - 1 else None)
        ax.axhline(0, color=GRAU, lw=0.5)
        ax.axvline(0, color=GRAU, lw=0.5)
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(titel, fontsize=9)
        ax.set_xlabel(f"σ = {komma(sxy, sigma_n)} {einheit}\nσz = {komma(sz, sigma_n)} {einheit}",
                      fontsize=8 if n <= 5 else 7, linespacing=1.2)
        ax.tick_params(labelsize=7.5)
        if not gemeinsam:
            ax.locator_params(nbins=3)
        print(f"  {titel}: sx {sx:.4f}  sy {sy:.4f}  sigma_xy {sxy:.4f}  sz {sz:.4f} {einheit}")
    axs[0].set_ylabel(f"Δy in {einheit}", fontsize=9)
    fig.supxlabel(f"Δx in {einheit}", fontsize=9)
    fig.legend(*axs[-1].get_legend_handles_labels(), loc="outside lower right", fontsize=8, handlelength=1.5)
    speichern(fig, OUT, name)


def zerlegung(p):
    """Zerlegt die Abweichungen p (n x 3, mm, Kamerarahmen) vom Mittel in entlang/quer zur Blickrichtung
    (Strahl vom Kameraursprung durch das Mittel). sigma_quer je Querachse (2 Achsen, vergleichbar mit 1D-σ)."""
    n = len(p)
    m = p.mean(axis=0)
    dist = np.linalg.norm(m)
    r = m / dist
    d = p - m
    l = d @ r
    q = d - np.outer(l, r)
    s_ent = l.std(ddof=1)
    s_quer = np.sqrt((q ** 2).sum() / (2 * (n - 1)))
    winkel_achse = np.degrees(np.arccos(np.clip(r[2], -1, 1)))
    # Kontrolle: Hauptachse der x-y-Kovarianz gegenueber der radialen Richtung (mx, my), Winkel 0..90 Grad
    ew, ev = np.linalg.eigh(np.cov(d[:, 0], d[:, 1], ddof=1))
    haupt = ev[:, 1]
    rad = m[:2] / np.linalg.norm(m[:2])
    winkel_ell = np.degrees(np.arccos(min(1.0, abs(haupt @ rad))))
    return dict(n=n, dist=dist, winkel=winkel_achse, quer=s_quer, ent=s_ent, ellipse=winkel_ell)


def blickrichtung_layer1(tmitte):
    """Layer 1: Positionsrauschen entlang und quer zur Blickrichtung je Tag (Punktdiagramm, log-y)."""
    tags = ("1", "3", "583", "584", "585", "586")
    erg = []
    print("\n== Positionsrauschen Layer 1: entlang/quer zur Blickrichtung (mm) ==")
    print("tag   n  |p| in mm  Winkel_Achse  s_quer  s_entlang  Verhaeltnis  Ellipse-vs-radial")
    for tag in tags:
        z = [r for r in tmitte if r["layer"] == "1" and r["tag_id"] == tag]
        p = np.array([[float(r[k]) for k in ("x_mm", "y_mm", "z_mm")] for r in z])
        e = zerlegung(p)
        erg.append(e)
        print(f"{tag:>4} {e['n']:3d} {e['dist']:9.0f} {e['winkel']:8.1f} deg {e['quer']:8.4f} {e['ent']:9.4f} "
              f"{e['ent'] / e['quer']:9.1f} {e['ellipse']:9.1f} deg")

    fig, ax = figur(0.45)
    x = np.arange(len(tags))
    dx = 0.11
    sq = np.array([e["quer"] for e in erg])
    se = np.array([e["ent"] for e in erg])
    ax.vlines(x, np.minimum(sq, se), np.maximum(sq, se), color=GRAU, lw=0.8, zorder=2)
    ax.plot(x - dx, sq, "o", ms=7, color=LAYER_FARBE[1], mec=LAYER_RAND[1], zorder=3,
            label="quer zur Blickrichtung")
    ax.plot(x + dx, se, "s", ms=6.5, color=LAYER_RAND[1], mec=LAYER_RAND[1], zorder=3,
            label="entlang der Blickrichtung")
    for xi, v, h in [(xi - dx, v, "right") for xi, v in zip(x, sq)] + [(xi + dx, v, "left") for xi, v in zip(x, se)]:
        ax.annotate(komma(float(f"{v:.2g}"), 2 if v < 1 else (1 if v < 10 else 0)), (xi, v),
                    xytext=(-7 if h == "right" else 7, 0), textcoords="offset points",
                    ha=h, va="center", fontsize=9)
    ax.axvline(1.5, color="#BBBBBB", lw=0.8, zorder=1)
    ax.set_xlim(-0.6, len(tags) - 0.4)
    ax.set_ylim(0.04, 120)
    ax.set_yscale("log")
    ax.text(0.5, 1.0, "Modul-Tags", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=9, color=GRAU)
    ax.text(3.5, 1.0, "Welt-Tags", transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=9, color=GRAU)
    ax.set_xticks(x, [f"Tag {t}\n{80 if t in ('1', '3') else 200} mm" for t in tags])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Standardabweichung σ in mm")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.95), ncols=1)
    speichern(fig, OUT, "positionsrauschen_layer1")


def positionsrauschen_einzeln(pos):
    tmitte = [r for r in pos if r["art"] == "tagmitte"]

    def reihe(sel):
        return tuple(np.array([float(r[k]) for r in sel]) for k in ("x_mm", "y_mm", "z_mm"))

    blickrichtung_layer1(tmitte)

    z2 = [r for r in tmitte if r["layer"] == "2"]
    tags = sorted({r["tag_id"] for r in z2})
    print(f"\n== Streuung Layer 2 (Tag {', '.join(tags)}, Abweichung vom Mittel je Stellung) ==")
    g = [(f"Stellung {st.split('_')[-1]}", *reihe([r for r in z2 if r["gruppe"] == st]))
         for st in sorted({r["gruppe"] for r in z2})]
    alle = max(max(a.std(ddof=1) for a in (x, y, z)) for _, x, y, z in g)
    mikro = alle < 0.1
    print(f"  Einheit: {'µm' if mikro else 'mm'} (groesste Std {alle:.4f} mm)")
    streuungsfiguren(g, 2, "µm" if mikro else "mm", 1000.0 if mikro else 1.0,
                     "positionsrauschen_layer2", 1 if mikro else 2, 0.34)


def main():
    pix = lesen(CSV / "rauschen_pixel.csv")
    pos = lesen(CSV / "rauschen_position.csv")
    bildrauschen(pix)
    positionsrauschen(pos)
    positionsrauschen_einzeln(pos)


if __name__ == "__main__":
    main()
