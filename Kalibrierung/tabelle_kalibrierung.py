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

    zeilen = [
        ["Intrinsik Handkamera", k(erg[("intrinsik", "rms_reprojektion_px")]), str(n_i),
         "Tiefenmaßstab (Distanzstücke)", k(ms_t, 2, True) + " \\%"],
        ["", "", "", "Seitenmaßstab $x$", k(ms_x, 2, True) + " \\%"],
        ["", "", "", "Seitenmaßstab $y$", k(ms_y, 2, True) + " \\%"],
        ["", "", "", "Restabweichung seitlich $x$ / $y$ (RMS)", f"{k(rest_x, 3)} / {k(rest_y, 3)} mm"],
        ["", "", "", "Rückkehr an den Anschlag $x$ / $y$", f"{k(rechnen_anschlag(dst, 'x'), 3, True)} / {k(rechnen_anschlag(dst, 'y'), 3, True)} mm"],
        None,
        ["Extrinsik Handkamera (Hand-Auge)", k(erg[("hand_auge", "reprojektion_verfeinert_px")]), str(n_h),
         "Position / Rotation der Kalibrierung (RMS)",
         f"{k(erg[('hand_auge', 'rms_position_mm')])} mm / {k(erg[('hand_auge', 'rms_rotation_deg')])}°"],
        ["", "", "", "Höhe der Distanzstücke in Roboterbasis (gemessen $-$ Soll)",
         " / ".join(k(x, 2, True) for x in h) + " mm"],
        ["", "", "", "Kamera zum Flansch gegen CAD, $\\Delta x$ / $\\Delta y$ / $\\Delta z$ (Hand-Auge $-$ CAD)",
         " / ".join(k(m - c, 2, True) for m, c in zip(kam, cad)) + " mm"],
    ]
    for r in sorted(d, key=lambda r: d[r]["hoehe"]):
        e = d[r]
        zeilen.append(["", "", "", f"Drehtest, Abstand {k(e['hoehe'], 0)} mm: RMS-Abstand Blattmitte / Kippen",
                       f"{k(e['rms_abstand'], 1)} mm / {k(e['kipp'], 1)}°"])
    s = ["\\begin{tabular}{lrrll}", "\\toprule",
         "Kalibrierung & Reprojektionsfehler in px & Aufnahmen & Prüfgröße & Ergebnis \\\\", "\\midrule"]
    for z in zeilen:
        s.append("\\midrule" if z is None else " & ".join(z) + " \\\\")
    s += ["\\bottomrule", "\\end{tabular}"]
    text = "\n".join(s) + "\n"
    OUT.mkdir(exist_ok=True)
    (OUT / "kalibrierung_kennwerte.tex").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
