"""LaTeX-Tabellen zum Positionsrauschen Layer 1 (booktabs, Dezimalkomma als Text).
Liest nur die CSVs aus csv/ (erzeugt von extrahieren_positionsrauschen.py), schreibt tabellen/*.tex und gibt sie aus.

  systematik_layer1.tex       Reprojektionsfehler gemeinsam vs. je Welt-Tag; Hoehe z der Module (voll3d) vs. Katalog-h
  subpix_vergleich_layer1.tex sigma je Einzelbild, Ecken pixel (Betrieb) gegen subpix (Vergleich), Faktor = sigma_pixel / sigma_subpix
"""
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
from plot_positionsrauschen import (lesen, rot_abweichungen, rotationen, sigma_kipp_gier,  # noqa: E402
                                    spalten, winkel_abw)

CSV = HIER / "csv"
OUT = HIER / "tabellen"
WELT = ("583", "584", "585", "586")


def k(x, n):
    return f"{x:.{n}f}".replace(".", ",")


def sig2(v):
    """Zwei signifikante Stellen, Dezimalkomma."""
    if v == 0:
        return "0"
    nk = max(0, 1 - int(np.floor(np.log10(abs(v)))))
    return k(float(f"{v:.2g}"), nk)


def sel(zeilen, **kw):
    return [r for r in zeilen if all(r[a] == b for a, b in kw.items())]


def tabular(spec, kopf, zeilen):
    s = ["\\begin{tabular}{" + spec + "}", "\\toprule", " & ".join(kopf) + " \\\\", "\\midrule"]
    for z in zeilen:
        s.append("\\midrule" if z is None else " & ".join(z) + " \\\\")
    s += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(s)


def systematik(kam, mod):
    reproj = []
    for name, v in [("gemeinsam (alle vier Welt-Tags)", "gemeinsam")] + [(f"Welt-Tag {t} allein", f"einzeln_{t}") for t in WELT]:
        zeile = [name]
        for e in ("pixel", "subpix"):
            r = np.array([float(x["reproj_px"]) for x in sel(kam, ecken=e, verfahren=v)])
            zeile += [k(r.mean(), 2), k(r.max(), 2)]
        reproj.append(zeile)
    # Kopf mit Unterzeile (Mittel/Max in px)
    t1 = ("\\begin{tabular}{lrrrr}\n\\toprule\n"
          "Lösung & \\multicolumn{2}{c}{Ecken pixel (Betrieb)} & \\multicolumn{2}{c}{Ecken subpix} \\\\\n"
          "\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}\n"
          " & Mittel in px & Max. in px & Mittel in px & Max. in px \\\\\n\\midrule\n"
          + "\n".join(" & ".join(z) + " \\\\" for z in reproj) + "\n\\bottomrule\n\\end{tabular}")
    hoehe = []
    for t in ("1", "3"):
        z = sel(mod, ecken="pixel", tag_id=t, verfahren="voll3d")
        zm = spalten(z, "z_mm")[:, 0].mean()
        h = float(z[0]["hoehe_h_mm"])
        hoehe.append([f"Tag {t}", k(zm, 1), k(h, 1), k(zm - h, 1)])
    t2 = tabular("lrrr", ["Modul-Tag", "mittleres $z$ (voll3d) in mm", "Katalog-$h$ in mm", "Differenz in mm"], hoehe)
    return t1 + "\n\n\\medskip\n\n" + t2 + "\n"


def sigmas(kam, mod, e):
    """σ je Einzelbild fuer eine Eckenvariante: Liste (Name, Einheit, Wert)."""
    z = sel(kam, ecken=e, verfahren="gemeinsam")
    p = spalten(z, "x_mm", "y_mm", "z_mm")
    s = p.std(axis=0, ddof=1)
    sk, sg = sigma_kipp_gier(rot_abweichungen(rotationen(z), lokal=False))
    out = [("Kameraposition $x$", "mm", s[0]), ("Kameraposition $y$", "mm", s[1]), ("Kameraposition $z$", "mm", s[2]),
           ("Kamera Kippen", "Grad", sk), ("Kamera Gieren", "Grad", sg)]
    for t in ("1", "3"):
        m = sel(mod, ecken=e, tag_id=t, verfahren="strahl_hoehe")
        q = spalten(m, "x_mm", "y_mm")
        out += [(f"Modul-Tag {t} $x$ (Strahl auf $h$)", "mm", q[:, 0].std(ddof=1)),
                (f"Modul-Tag {t} $y$ (Strahl auf $h$)", "mm", q[:, 1].std(ddof=1)),
                (f"Modul-Tag {t} Gieren", "Grad", winkel_abw(spalten(m, "yaw_deg")[:, 0]).std(ddof=1))]
    rp = np.mean([float(r["reproj_px"]) for r in z])
    out.append(("gemeinsamer Reprojektionsfehler (Mittel)", "px", rp))
    return out


def subpix_vergleich(kam, mod):
    a, b = sigmas(kam, mod, "pixel"), sigmas(kam, mod, "subpix")
    zeilen = []
    for (name, einh, vp), (_, _, vs) in zip(a, b):
        zeilen.append([name, einh, sig2(vp), sig2(vs), k(vp / vs, 1)])
    t = tabular("llrrr", ["Größe", "Einheit", "$\\sigma$ pixel", "$\\sigma$ subpix", "Faktor"], zeilen)
    return t + "\n"


def main():
    kam = lesen(CSV / "kamerapose_layer1.csv")
    mod = lesen(CSV / "modulposition_layer1.csv")
    OUT.mkdir(exist_ok=True)
    for name, text in (("systematik_layer1", systematik(kam, mod)),
                       ("subpix_vergleich_layer1", subpix_vergleich(kam, mod))):
        (OUT / f"{name}.tex").write_text(text, encoding="utf-8")
        print(f"\n== {name}.tex ==\n{text}")


if __name__ == "__main__":
    main()
