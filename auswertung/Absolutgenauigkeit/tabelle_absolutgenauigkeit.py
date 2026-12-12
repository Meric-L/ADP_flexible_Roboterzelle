"""LaTeX-Tabelle der Absolutgenauigkeit (booktabs, Dezimalkomma). Liest nur csv/absolutgenauigkeit.csv,
schreibt tabellen/absolutgenauigkeit.tex und gibt Tabelle und Kennwerte (RMS je Layer, Spannweite der Diagonale) aus."""
import csv
import math
from pathlib import Path

HIER = Path(__file__).resolve().parent
MINUS = "$-$"


def k(x, n=1, vz=False):
    x = 0.0 if round(x, n) == 0 else x  # kein "-0,0"
    s = f"{x:+.{n}f}" if vz and x != 0 else f"{x:.{n}f}"
    return s.replace(".", ",").replace("-", MINUS)


def main():
    with open(HIER / "csv" / "absolutgenauigkeit.csv", newline="", encoding="utf-8") as f:
        z = [{a: (b if a == "hinweis" else float(b)) for a, b in r.items()} for r in csv.DictReader(f)]
    s = ["\\begin{tabular}{@{}lrrrrrrrr@{}}", "\\toprule",
         " & \\multicolumn{2}{c}{Laser (Soll)} & \\multicolumn{3}{c}{Layer~1} & \\multicolumn{3}{c}{Layer~2} \\\\",
         "\\cmidrule(lr){2-3}\\cmidrule(lr){4-6}\\cmidrule(l){7-9}",
         "Lage & $x$ & $y$ & $\\Delta x$ & $\\Delta y$ & $|\\Delta|$ & $\\Delta x$ & $\\Delta y$ & $|\\Delta|$ \\\\",
         "\\midrule"]
    for r in z:
        stern = ""  # kein Sternchen an Lage 1 (Hinweis "P1 nur aus 2 Abstaenden" steht nur in der CSV; Entscheidung Meric 10.12.2026)
        s.append(" & ".join([f"{int(r['versuch'])}{stern}", k(r["tag3_soll_x_mm"]), k(r["tag3_soll_y_mm"]),
                             k(r["l1_dx_mm"], 1, True), k(r["l1_dy_mm"], 1, True), k(r["l1_fehler_mm"]),
                             k(r["l2_dx_mm"], 1, True), k(r["l2_dy_mm"], 1, True), k(r["l2_fehler_mm"])]) + " \\\\")
    rms1 = math.sqrt(sum(r["l1_fehler_mm"] ** 2 for r in z) / len(z))
    rms2 = math.sqrt(sum(r["l2_fehler_mm"] ** 2 for r in z) / len(z))
    s += ["\\midrule", f"RMS & & & & & {k(rms1)} & & & {k(rms2)} \\\\", "\\bottomrule", "\\end{tabular}"]
    text = "\n".join(s) + "\n"
    (HIER / "tabellen").mkdir(exist_ok=True)
    (HIER / "tabellen" / "absolutgenauigkeit.tex").write_text(text, encoding="utf-8")
    print(text)
    d = [r["diagonale_mm"] for r in z]
    print(f"RMS |Delta| Layer 1: {rms1:.1f} mm, Layer 2: {rms2:.1f} mm")
    print(f"Diagonale (Laser, gleicher Tisch): {min(d):.1f} bis {max(d):.1f} mm, Spannweite {max(d) - min(d):.1f} mm")
    print("Drehung Layer 1 / Layer 2 in Grad:", [(r["l1_ddrehung_deg"], r["l2_ddrehung_deg"]) for r in z])


if __name__ == "__main__":
    main()
