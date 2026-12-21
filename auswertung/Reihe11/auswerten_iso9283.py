"""WF3/FF9 nach ISO 9283 (Reihe 11): liest nur csv/reihe11_ablage.csv, schreibt csv/reihe11_iso9283.csv.

Kriterium ist ein Kreis um den Sollpunkt im Blatt-KS (Entscheidung Meric 21.12.2026, ersetzt den 95-%-Radius aus
auswerten_r95.py). Je Pose und Layer mit den Kennwerten von ISO 9283, angewendet auf die Lage des abgelegten Wuerfels:
  AP  = Abstand des Mittelpunkts der Ablagen (mu_x, mu_y) vom Soll (0, 0)                     (Positioniergenauigkeit)
  l_j = Abstand jeder Ablage vom Mittelpunkt ihrer Pose, l_quer = Mittel, S_l = Std (ddof=1)
  RP  = l_quer + 3 S_l                                                                         (Wiederholgenauigkeit)
  WF3 erfuellt, wenn AP + RP <= 5 mm; FF9 erfuellt, wenn AP + RP <= 10 mm (Streukreis samt Versatz im Zielkreis).
Abweichend von der Norm 4-5 statt 30 Zyklen je Pose (Pose 3b Layer 2 nur 2), daher zusaetzlich RP gepoolt ueber alle
gewerteten Posen (alle l_j eines Layers zusammen).

Ausreisser: Pose 4 wird nicht gewertet (Entscheidung Meric 21.12.2026). Dort legte die Planung Gelenk 3 genau auf
seine Grenze, der Roboter blieb etwa 2 Grad davor stehen und meldete die Fahrt als beendet (Kap. 5, Ursachen des
Ablagefehlers, "Gelenkgrenzen"). Pose 4 bleibt in der CSV und in der Tabelle, Spalte gewertet = 0.

Zeilen pose = "gesamt" je Layer (nur gewertete Posen): RP gepoolt, AP Mittel und Maximum, groesstes AP + RP,
Zahl der Posen mit WF3 bzw. FF9 erfuellt, Ablagen im 5-mm-Kreis.
"""
import csv
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
CSV = HIER / "csv"
POSEN = ["1", "2", "3a", "3b", "4", "5", "6", "7"]
AUSREISSER = {"4"}
WF3_MM = 5.0
FF9_MM = 10.0


def lesen(pfad):
    with open(pfad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def f3(x):
    return "" if x is None or not np.isfinite(x) else f"{x:.3f}"


def main():
    rows = lesen(CSV / "reihe11_ablage.csv")
    out = []
    for layer in (1, 2):
        gewertet_l, aps, summen = [], [], []
        n_kreis = n_ges = 0
        for p in POSEN:
            xy = np.array([[float(r["dx_mm"]), float(r["dy_mm"])] for r in rows
                           if r["pose_label"] == p and int(r["layer"]) == layer])
            if not len(xy):
                continue
            mu = xy.mean(axis=0)
            ap = float(np.hypot(*mu))
            l = np.hypot(*(xy - mu).T)
            s_l = float(l.std(ddof=1)) if len(l) > 1 else float("nan")
            rp = float(l.mean() + 3 * s_l)
            k = int((np.hypot(*xy.T) <= WF3_MM).sum())
            gewertet = p not in AUSREISSER
            out.append(dict(layer=layer, pose=p, n=len(xy), gewertet=int(gewertet), mu_x_mm=f3(mu[0]), mu_y_mm=f3(mu[1]),
                            ap_mm=f3(ap), l_mittel_mm=f3(float(l.mean())), s_l_mm=f3(s_l), rp_mm=f3(rp),
                            ap_plus_rp_mm=f3(ap + rp), n_im_kreis=k, wf3=int(ap + rp <= WF3_MM), ff9=int(ap + rp <= FF9_MM)))
            if gewertet:
                gewertet_l.append(l)
                aps.append(ap)
                summen.append(ap + rp)
                n_kreis += k
                n_ges += len(xy)
        l_all = np.concatenate(gewertet_l)
        out.append(dict(layer=layer, pose="gesamt", n=n_ges, gewertet=1, mu_x_mm="", mu_y_mm="",
                        ap_mm=f3(float(np.mean(aps))), ap_max_mm=f3(float(np.max(aps))),
                        l_mittel_mm=f3(float(l_all.mean())), s_l_mm=f3(float(l_all.std(ddof=1))),
                        rp_mm=f3(float(l_all.mean() + 3 * l_all.std(ddof=1))), ap_plus_rp_mm=f3(float(np.max(summen))),
                        n_im_kreis=n_kreis, wf3=sum(s <= WF3_MM for s in summen), ff9=sum(s <= FF9_MM for s in summen),
                        n_posen=len(summen)))
    felder = ["layer", "pose", "n", "gewertet", "mu_x_mm", "mu_y_mm", "ap_mm", "ap_max_mm", "l_mittel_mm", "s_l_mm",
              "rp_mm", "ap_plus_rp_mm", "n_im_kreis", "wf3", "ff9", "n_posen"]
    with open(CSV / "reihe11_iso9283.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=felder)
        w.writeheader()
        w.writerows(out)
    for r in out:
        print({k: v for k, v in r.items() if v != ""})


if __name__ == "__main__":
    main()
