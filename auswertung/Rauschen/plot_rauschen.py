"""Abbildungen zu Bild- und Positionsrauschen. Liest nur die CSVs aus csv/."""
import csv
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import (LAYER_FARBE, LAYER_NAME, LAYER_RAND, GRAU, figur, speichern, TEXTBREITE_IN)  # noqa: E402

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
                           textcoords="offset points", ha="center", fontsize=10)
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


def streupanel(ax, dx, dy, layer, lim, label=None):
    """Streupanel: Abweichungen (dx, dy), gestrichelte 2σ-Ellipse, Achsen durch 0, symmetrische Grenzen, quadratisch."""
    ax.scatter(dx, dy, s=10, color=LAYER_FARBE[layer], edgecolor=LAYER_RAND[layer], linewidth=0.5, zorder=3)
    ax.plot(*ellipse_2sigma(dx, dy), color=LAYER_RAND[layer], ls="--", lw=1.0, label=label)
    ax.axhline(0, color=GRAU, lw=0.5)
    ax.axvline(0, color=GRAU, lw=0.5)
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal", adjustable="box")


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


def zwei_stellen(v):
    """Zwei signifikante Stellen mit Dezimalkomma."""
    nachkomma = max(0, 1 - int(np.floor(np.log10(abs(v)))))
    return komma(float(f"{v:.2g}"), nachkomma)


def blickrichtung_layer1(tmitte):
    """Layer 1: je Tag ein Streupanel (Δx, Δy im Kamerarahmen) mit 2σ-Ellipse und projizierter Blickrichtung;
    darunter σ quer und entlang der Blickrichtung aus zerlegung()."""
    tags = ("1", "3", "583", "584", "585", "586")
    print("\n== Positionsrauschen Layer 1: entlang/quer zur Blickrichtung (mm) ==")
    kopf_tabelle()
    # Feste Geometrie in Zoll: 4 Spalten x 2 Zeilen, Schrift in Endgroesse (11 pt Titel/Achsen, 10 pt Rest)
    b = TEXTBREITE_IN
    rand_l, rand_r, luecke = 0.55, 0.05, 0.40
    seite = (b - rand_l - rand_r - 3 * luecke) / 4
    kopf, titel, fuss, zwischen = 0.20, 0.42, 0.95, 0.06  # Zeilenueberschrift, Titel, Ticks+Achsenbeschr.+Werte
    zeile_h = kopf + titel + seite + fuss
    h = 2 * zeile_h + zwischen
    fig = plt.figure(figsize=(b, h))
    zeilen = (("ModulTags", ("1", "3")), ("WorldTags", ("583", "584", "585", "586")))
    axs = []
    for zi, (name, tags) in enumerate(zeilen):
        unten = h - (zi + 1) * zeile_h - zi * zwischen + fuss
        fig.text(0.02 / b, (unten + seite + titel + kopf / 2) / h, name, ha="left", va="center", fontsize=10,
                 color=GRAU)
        for ci, tag in enumerate(tags):
            ax = fig.add_axes([(rand_l + ci * (seite + luecke)) / b, unten / h, seite / b, seite / h])
            z = [r for r in tmitte if r["layer"] == "1" and r["tag_id"] == tag]
            p = np.array([[float(r[k]) for k in ("x_mm", "y_mm", "z_mm")] for r in z])
            e = zerlegung(p)
            tabellenzeile(tag, e, p, z)
            d = p[:, :2] - p[:, :2].mean(axis=0)
            lim = 1.3 * np.abs(np.concatenate([d[:, 0], d[:, 1], *ellipse_2sigma(d[:, 0], d[:, 1])])).max()
            erste = not axs
            streupanel(ax, d[:, 0], d[:, 1], 1, lim, label="2σ-Ellipse" if erste else None)
            r = p.mean(axis=0)[:2]
            r = r / np.linalg.norm(r)
            ax.plot([-2 * lim * r[0], 2 * lim * r[0]], [-2 * lim * r[1], 2 * lim * r[1]], color=GRAU, lw=0.8,
                    zorder=2, label="Blickrichtung (projiziert)" if erste else None)
            ax.set_xlim(-lim, lim)
            ax.set_ylim(-lim, lim)
            ax.set_title(f"Tag {tag}\n({80 if tag in ('1', '3') else 200} mm)", linespacing=1.15)
            ax.locator_params(nbins=3)
            ax.set_xlabel("Δx in mm")
            if ci == 0:
                ax.set_ylabel("Δy in mm")
            ax.text(0.5, -0.55, f"quer: {zwei_stellen(e['quer'])} mm\nentlang: {zwei_stellen(e['ent'])} mm",
                    transform=ax.transAxes, ha="center", va="top", fontsize=10, linespacing=1.3)
            axs.append(ax)
    x_leg = (rand_l + 2 * (seite + luecke) + 0.15) / b
    y_leg = (h - kopf - titel - seite / 2) / h
    fig.legend(*axs[0].get_legend_handles_labels(), loc="center left", bbox_to_anchor=(x_leg, y_leg),
               fontsize=10, handlelength=2.0, labelspacing=0.6)
    print(f"Figurgroesse: {b * 72.27:.1f} x {h * 72.27:.1f} pt")
    speichern(fig, OUT, "positionsrauschen_layer1")


def tabellenzeile(name, e, p, pos_zeilen):
    """Kennzahlen-Zeile (Layer 1 und 2 gleich) aus den Tagmitte-Zeilen eines Tags."""
    sx, sy, sz = (p[:, i].std(ddof=1) for i in range(3))
    wk = np.degrees(np.arctan2(np.hypot(*p.mean(axis=0)[:2]), p.mean(axis=0)[2]))
    rep = np.mean([float(r["reproj_px"]) for r in pos_zeilen])
    pxmm = np.mean([float(r["px_pro_mm"]) for r in pos_zeilen])
    print(f"{name:>6} {e['n']:3d} {e['dist']:8.1f} {wk:6.2f} {sx:8.4f} {sy:8.4f} {sz:8.4f} {e['quer']:8.4f} "
          f"{e['ent']:9.4f} {e['ent'] / e['quer']:7.1f} {e['ellipse']:6.1f} {rep:7.3f} {pxmm:6.3f}")
    return wk


def kopf_tabelle():
    print("tag      n  |p| mm  Strahl  sx_mm    sy_mm    sz_mm    quer_mm  entl_mm   Verh.  Ell-rad  reproj  px/mm")


def positionsrauschen_layer2(tmitte):
    """Layer 2: ein Streupanel (Tag der stationaeren Serie) im Stil eines Layer-1-Panels, Legende rechts."""
    z = [r for r in tmitte if r["layer"] == "2"]
    tags = sorted({r["tag_id"] for r in z})
    assert len(tags) == 1, tags
    tag = tags[0]
    p = np.array([[float(r[k]) for k in ("x_mm", "y_mm", "z_mm")] for r in z])
    e = zerlegung(p)
    print("\n== Positionsrauschen Layer 2: entlang/quer zur Blickrichtung (mm) ==")
    kopf_tabelle()
    wk = tabellenzeile(f"{tag}", e, p, z)
    m = p.mean(axis=0)
    if wk < 3:
        print(f"HINWEIS: Strahlwinkel {wk:.2f} Grad < 3 Grad, |(px,py)| = {np.hypot(*m[:2]):.2f} mm von |p| = "
              f"{e['dist']:.1f} mm: die projizierte Blickrichtung ist kurz/schlecht bestimmt.")
    d = p[:, :2] - m[:2]
    sig_max = max(p[:, i].std(ddof=1) for i in range(3))
    mikro = sig_max < 0.1
    einheit, f = ("µm", 1000.0) if mikro else ("mm", 1.0)
    print(f"  Einheit: {einheit} (groesste Std {sig_max:.4f} mm)")
    d = d * f
    lim = 1.3 * np.abs(np.concatenate([d[:, 0], d[:, 1], *ellipse_2sigma(d[:, 0], d[:, 1])])).max()

    # gleiche Panelgroesse wie in positionsrauschen_layer1; halbe Textbreite, Panel links, Legende rechts
    b = TEXTBREITE_IN
    rand_l, rand_r, luecke = 0.55, 0.05, 0.40
    seite = (b - rand_l - rand_r - 3 * luecke) / 4
    titel, fuss = 0.25, 0.95
    h = titel + seite + fuss
    fig = plt.figure(figsize=(b, h))
    ax = fig.add_axes([rand_l / b, fuss / h, seite / b, seite / h])
    streupanel(ax, d[:, 0], d[:, 1], 2, lim, label="2σ-Ellipse")
    r = m[:2] / np.linalg.norm(m[:2])
    ax.plot([-2 * lim * r[0], 2 * lim * r[0]], [-2 * lim * r[1], 2 * lim * r[1]], color=GRAU, lw=0.8,
            zorder=2, label="Blickrichtung (projiziert)")
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_title(f"Tag {tag} (80 mm)")
    ax.locator_params(nbins=3)
    ax.set_xlabel(f"Δx in {einheit}")
    ax.set_ylabel(f"Δy in {einheit}")
    q, en = (zwei_stellen(v * f) for v in (e["quer"], e["ent"]))
    ax.text(0.5, -0.55, f"quer: {q} {einheit}\nentlang: {en} {einheit}",
            transform=ax.transAxes, ha="center", va="top", fontsize=10, linespacing=1.3)
    x_leg = (rand_l + seite + 0.6) / b
    fig.legend(*ax.get_legend_handles_labels(), loc="center left", bbox_to_anchor=(x_leg, (fuss + seite / 2) / h),
               fontsize=10, handlelength=2.0, labelspacing=0.6)
    print(f"Figurgroesse: {b * 72.27:.1f} x {h * 72.27:.1f} pt")
    speichern(fig, OUT, "positionsrauschen_layer2")


def positionsrauschen_einzeln(pos):
    tmitte = [r for r in pos if r["art"] == "tagmitte"]
    blickrichtung_layer1(tmitte)
    positionsrauschen_layer2(tmitte)


def main():
    pix = lesen(CSV / "rauschen_pixel.csv")
    pos = lesen(CSV / "rauschen_position.csv")
    bildrauschen(pix)
    positionsrauschen(pos)
    positionsrauschen_einzeln(pos)


if __name__ == "__main__":
    main()
