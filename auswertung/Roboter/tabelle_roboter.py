"""LaTeX-Tabelle der Roboter-Kennwerte (booktabs, Dezimalkomma als Text). Liest nur csv/roboter_bilder.csv.

Schreibt tabellen/roboter_kennwerte.tex: Rauschen, Wiederholgenauigkeit, Rueckkehr (Hand) mit n sowie
l_mean / s_l / RP fuer Kamera (2D) und Flansch (3D) in µm; dazu die Datenblattangabe als Literaturzeile.
"""
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import roboter_kern as kern  # noqa: E402

UM = 1000.0


def k(x, n=1):
    return f"{x * UM:.{n}f}".replace(".", ",")


def zeile(name, s, n):
    a, b = s["kam"], s["fl"]
    return " & ".join([name, str(s["n"])] + [k(a[w], n) for w in ("l", "s", "rp")] + [k(b[w], n) for w in ("l", "s", "rp")]) + " \\\\"


def main():
    rows = kern.lesen()
    z = [("Rauschen (Roboter still)", kern.serie(rows, "rauschen"), 1),
         ("Wiederholgenauigkeit (gleiche Vorpose)", kern.serie(rows, "auto"), 0),
         ("Rückkehr (Hand geführt)", kern.serie(rows, "hand"), 0)]
    t = ["\\begin{tabular}{lrrrrrrr}", "\\toprule",
         " & & \\multicolumn{3}{c}{Kamera (2D) in µm} & \\multicolumn{3}{c}{Flansch (3D) in µm} \\\\",
         "\\cmidrule(lr){3-5}\\cmidrule(lr){6-8}",
         "Messung & $n$ & $\\bar{l}$ & $S_l$ & RP & $\\bar{l}$ & $S_l$ & RP \\\\", "\\midrule"]
    t += [zeile(*a) for a in z]
    t += ["\\midrule",
          "Datenblatt Franka FR3 (R02212) & & & & & & & $\\pm 100$ \\\\", "\\bottomrule", "\\end{tabular}"]
    (HIER / "tabellen").mkdir(exist_ok=True)
    (HIER / "tabellen" / "roboter_kennwerte.tex").write_text("\n".join(t) + "\n", encoding="utf-8")
    print("\n".join(t))
    laufversatz(rows)


def laufversatz(rows):
    """Versatz zwischen den vier Laeufen der Auto-Zyklen (Neuverbinden), Konsole + tabellen/roboter_laufversatz.csv."""
    v = kern.lauf_versatz(rows, "auto")
    print("\n== Lauf-Versatz Wiederholgenauigkeit (auto), in µm ==")
    for lauf, n, _, _ in v["laeufe"]:
        print(f"Lauf {lauf}: {n} Zyklen")
    zeilen = ["lauf_a,lauf_b,versatz_kamera_um,versatz_flansch_um"]
    for i, j, dk, df in v["paare"]:
        print(f"Lauf {i} -> {j}: Kamera {dk * UM:6.0f}  Flansch {df * UM:6.0f}")
        zeilen.append(f"{i},{j},{dk * UM:.1f},{df * UM:.1f}")
    (gk, gf), (zk, zf) = v["rp_gepoolt"], v["rp_zentriert"]
    print(f"max: Kamera {max(p[2] for p in v['paare']) * UM:.0f}  Flansch {max(p[3] for p in v['paare']) * UM:.0f}")
    print(f"RP gepoolt Kamera {gk * UM:.0f} / Flansch {gf * UM:.0f};  RP je Lauf zentriert Kamera {zk * UM:.0f} / Flansch {zf * UM:.0f}")
    zeilen.append(f"rp_gepoolt,,{gk * UM:.1f},{gf * UM:.1f}")
    zeilen.append(f"rp_je_lauf_zentriert,,{zk * UM:.1f},{zf * UM:.1f}")
    (HIER / "tabellen" / "roboter_laufversatz.csv").write_text("\n".join(zeilen) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
