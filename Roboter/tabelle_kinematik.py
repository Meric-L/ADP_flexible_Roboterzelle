"""LaTeX-Tabelle zum Kinematik-Test (booktabs, Dezimalkomma als Text). Liest nur csv/kinematik_stellungen.csv.

Schreibt tabellen/kinematik.tex: je Stellung Gelenkwinkel q1..q7 (Grad), Ecken, Δx/Δy/Δz/|Δ| (mm) zur Stellung 1,
Rotationsdifferenz (Grad) und Streuung (µm).
"""
import csv
from pathlib import Path

HIER = Path(__file__).resolve().parent


def k(x, n):
    return f"{float(x):.{n}f}".replace(".", ",").replace("-", "$-$")


def main():
    rows = list(csv.DictReader(open(HIER / "csv" / "kinematik_stellungen.csv", encoding="utf-8")))
    t = ["\\begin{tabular}{c" + "r" * 7 + "r" + "rrrr" + "rr" + "}", "\\toprule",
         " & \\multicolumn{7}{c}{Gelenkwinkel in Grad} & & \\multicolumn{4}{c}{Abweichung zu Stellung 1 in mm} & & \\\\",
         "\\cmidrule(lr){2-8}\\cmidrule(lr){10-13}",
         "Nr. & $q_1$ & $q_2$ & $q_3$ & $q_4$ & $q_5$ & $q_6$ & $q_7$ & Ecken & $\\Delta x$ & $\\Delta y$ & $\\Delta z$ & $|\\Delta|$ & Rot. in Grad & Streuung in µm \\\\",
         "\\midrule"]
    for r in rows:
        ref = r["stellung"] == "1"
        d = ["--"] * 5 if ref else [k(r[c], 2) for c in ("dx_mm", "dy_mm", "dz_mm", "d_mm")] + [k(r["rot_deg"], 2)]
        t.append(" & ".join([r["stellung"]] + [k(r[f"q{i}_deg"], 0) for i in range(1, 8)] + [r["ecken"]] + d + [k(r["streuung_um"], 1)]) + " \\\\")
    t += ["\\bottomrule", "\\end{tabular}"]
    (HIER / "tabellen").mkdir(exist_ok=True)
    (HIER / "tabellen" / "kinematik.tex").write_text("\n".join(t) + "\n", encoding="utf-8")
    print("\n".join(t))


if __name__ == "__main__":
    main()
