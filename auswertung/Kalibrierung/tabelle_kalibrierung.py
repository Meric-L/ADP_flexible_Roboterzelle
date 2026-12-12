"""LaTeX-Tabelle der Kennwerte beider Kalibrierungen der Handkamera (booktabs, Dezimalkomma als Text).
Liest nur die CSVs aus csv/ (erzeugt von extrahieren_kalibrierung.py), schreibt tabellen/kalibrierung_kennwerte.tex und gibt sie aus."""
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
from plot_kalibrierung import lesen, rechnen_anschlag, rechnen_drehtest, rechnen_seitlich, rechnen_tiefe  # noqa: E402

OUT = HIER / "tabellen"
MINUS = "$-$"


def k(x, n=2, vz=False):
    s = f"{x:+.{n}f}" if vz else f"{x:.{n}f}"
    return s.replace(".", ",").replace("-", MINUS)


def main():
    erg = {(r["gruppe"], r["groesse"]): float(r["wert"]) for r in lesen("kalibrierung_ergebnis.csv")}
    dst, dreh = lesen("distanzstuecke.csv"), lesen("drehtest_versuche.csv")
    ms_t = rechnen_tiefe(dst)
    ms_x, rest_x = rechnen_seitlich(dst, "x")
    ms_y, rest_y = rechnen_seitlich(dst, "y")
    h = [float(r["abweichung_mm"]) for r in dst if r["panel"] == "hoehe"]
    kam = [erg[("kamera_im_flansch_mm", a)] for a in "xyz"]
    cad = [erg[("cad_soll_mm", a)] for a in "xyz"]
    d = rechnen_drehtest(dreh)
    n_i, n_h = int(erg[("intrinsik", "anzahl_aufnahmen")]), int(erg[("hand_auge", "anzahl_aufnahmen")])

    # Zweispaltig (Prüfgröße | Ergebnis) mit einer Kopfzeile je Kalibrierung, passt ohne \resizebox in die
    # Textbreite (Review Meric 09.12.2026: alte fünfspaltige Fassung "extrem hässlich").
    dr = [d[r] for r in sorted(d, key=lambda r: d[r]["hoehe"])]
    abst = " / ".join(k(e["hoehe"], 0) for e in dr)
    zeilen = [
        ("kopf", f"Intrinsik Handkamera ({n_i} Aufnahmen, Reprojektionsfehler "
                 f"{k(erg[('intrinsik', 'rms_reprojektion_px')])}\\,px)"),
        ["Maßstab Tiefe (Distanzstücke)", k(ms_t, 2, True) + "\\,\\%"],
        ["Maßstab seitlich $x$ / $y$", f"{k(ms_x, 2, True)} / {k(ms_y, 2, True)}\\,\\%"],
        ["Restabweichung seitlich $x$ / $y$ (RMS)", f"{k(rest_x, 3)} / {k(rest_y, 3)}\\,mm"],
        ["Rückkehr an den Anschlag $x$ / $y$",
         f"{k(rechnen_anschlag(dst, 'x'), 3, True)} / {k(rechnen_anschlag(dst, 'y'), 3, True)}\\,mm"],
        ("kopf", f"Hand-Auge-Kalibrierung ({n_h} Aufnahmen, Reprojektionsfehler "
                 f"{k(erg[('hand_auge', 'reprojektion_verfeinert_px')], 1)}\\,px)"),
        ["Restfehler Position / Drehung (RMS)",
         f"{k(erg[('hand_auge', 'rms_position_mm')])}\\,mm / {k(erg[('hand_auge', 'rms_rotation_deg')])}°"],
        ["Höhe der Distanzstücke in der Basis (gemessen $-$ Soll)", " / ".join(k(x, 2, True) for x in h) + "\\,mm"],
        ["Kamera im Flansch gegen CAD, $\\Delta x$ / $\\Delta y$ / $\\Delta z$",
         " / ".join(k(m - c, 1, True) for m, c in zip(kam, cad)) + "\\,mm"],
        [f"Drehtest {abst}\\,mm: RMS-Abstand der Blattmitte", " / ".join(k(e["rms_abstand"], 1) for e in dr) + "\\,mm"],
        [f"Drehtest {abst}\\,mm: Kippen der Blattnormale", " / ".join(k(e["kipp"], 1) for e in dr) + "°"],
    ]
    s = ["\\begin{tabular}{@{}lr@{}}", "\\toprule", "Prüfgröße & Ergebnis \\\\"]
    for z in zeilen:
        if isinstance(z, tuple):
            s += ["\\midrule", f"\\multicolumn{{2}}{{@{{}}l}}{{\\textbf{{{z[1]}}}}} \\\\"]
        else:
            s.append(" & ".join(z) + " \\\\")
    s += ["\\bottomrule", "\\end{tabular}"]
    text = "\n".join(s) + "\n"
    OUT.mkdir(exist_ok=True)
    (OUT / "kalibrierung_kennwerte.tex").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
