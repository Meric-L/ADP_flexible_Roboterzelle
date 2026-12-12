"""Extrahiert die Bilder der Roboter-Wiederholgenauigkeit aus den Rohdaten (Bild-JSON) in CSV.

Ausgabe: csv/roboter_bilder.csv (eine Zeile je Bild: Kamera x/y auf der Brettebene, Flanschposition,
eingelernte Pose P, Gueltigkeit) und csv/roboter_rueckkehr.csv (Hand-Zyklen: Abweichung vom Mittel + RP) und csv/roboter_quellen.csv (Pfad, Bytes, sha256 der gelesenen JSON).
Gueltigkeitsregeln und Laufentrennung spiegeln tools/wiederholgenauigkeit/bericht.py (ADP_flexible_Roboterzelle,
Branch roboter-wiederholgenauigkeit, Commit e9e3736); die Kennzahlen selbst berechnet roboter_kern.py.
Rauschen: nur Lauf 1 (27 Bilder, Roboter steht), wie im Bericht (Lauf 2 hat 4 Bilder nach einer Fahrt).
"""
import os
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
REIHE = "01_roboter_wiederholgenauigkeit/rohdaten"
SERIEN = [  # (Serie, Session, Ordner)
    ("rauschen", "2026-11-09_160215", "02_rauschen"),
    ("auto", "2026-11-09_160215", "03_zyklen_auto"),
    ("hand", "2026-11-09_163746", "04_zyklen_hand"),
]
SOLL_ECKEN = 60  # innere ChArUco-Ecken 11x7
P_TOL_MM = 5.0   # Flansch weiter von P entfernt -> Aufnahme nicht an P
SPALTEN = ["serie", "datei", "index", "lauf", "zyklus", "burst", "n_ecken", "cam_x_mm", "cam_y_mm",
           "fl_x_mm", "fl_y_mm", "fl_z_mm", "p_x_mm", "p_y_mm", "p_z_mm", "settled", "bewegt",
           "abstand_p_mm", "verwendet", "grund"]


def grund(r):
    """Ausschlussgrund wie `ausschlussgrund` im Bericht (gleiche Reihenfolge); None = verwendet."""
    if r["settled"] is False or r["bewegt"]:
        return "Roboter in Bewegung"
    if r["abstand_p_mm"] is not None and r["abstand_p_mm"] > P_TOL_MM:
        return f"abseits von P ({r['abstand_p_mm']:.0f} mm)"
    if not r["ok"]:
        return "Messung fehlgeschlagen"
    if r["n_ecken"] != SOLL_ECKEN:
        return f"nur {r['n_ecken']} Ecken"
    if r["settled"] is None:
        return "kein Beruhigungsstatus"
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--daten", default=os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten"), help="Wurzel der Messdaten")
    wurzel = Path(ap.parse_args().daten).expanduser()

    zeilen, quellen = [], []
    for serie, sess, ordner in SERIEN:
        pfade = sorted((wurzel / REIHE / sess / ordner).glob("*.json"))
        if not pfade:
            sys.exit(f"Keine JSON in {wurzel / REIHE / sess / ordner}")
        rows = []
        for pfad in pfade:
            roh = pfad.read_bytes()
            d = json.loads(roh)
            c, m, a = d.get("client") or {}, d.get("messung") or {}, (d.get("client") or {}).get("actual") or {}
            ok = bool(m.get("ok"))
            fl = (a.get("flangeInBase") or {}).get("position")
            p = (((c.get("taught") or {}).get("P") or {}).get("flangeInBase") or {}).get("position")
            fl = np.array(fl, float) * 1000 if fl else None
            p = np.array(p, float) * 1000 if p else None
            rows.append(dict(
                serie=serie, datei=str(pfad.relative_to(wurzel)), index=int(d["index"]), zyklus=c.get("cycle"),
                burst=c.get("burstIndex"), ok=ok, n_ecken=int(m.get("nCorners") or 0) if ok else 0,
                cam=m.get("centerOnBoardMm") if ok else None, fl=fl, p=p, settled=a.get("settled"),
                bewegt=a.get("movedDuringCapture"),
                abstand_p_mm=float(np.linalg.norm(fl - p)) if fl is not None and p is not None else None,
                _roh=roh))
        # Laeufe trennen: neuer Lauf, sobald `cycle` kleiner wird als beim vorigen Bild
        rows.sort(key=lambda r: r["index"])
        lauf, last = 1, None
        for r in rows:
            if last is not None and r["zyklus"] is not None and r["zyklus"] < last:
                lauf += 1
            r["lauf"] = lauf
            if r["zyklus"] is not None:
                last = r["zyklus"]
        if serie == "rauschen":
            rows = [r for r in rows if r["lauf"] == 1]
        for r in rows:
            r["grund"] = grund(r)
            if r["grund"] is None and (r["cam"] is None or r["fl"] is None or r["p"] is None):
                sys.exit(f"Fehlende Werte bei verwendetem Bild {r['datei']}")
            cam, fl, p = r["cam"] or [None, None], r["fl"] if r["fl"] is not None else [None] * 3, \
                r["p"] if r["p"] is not None else [None] * 3
            zeilen.append(dict(
                serie=serie, datei=Path(r["datei"]).name, index=r["index"], lauf=r["lauf"], zyklus=r["zyklus"],
                burst=r["burst"], n_ecken=r["n_ecken"], cam_x_mm=cam[0], cam_y_mm=cam[1],
                fl_x_mm=fl[0], fl_y_mm=fl[1], fl_z_mm=fl[2], p_x_mm=p[0], p_y_mm=p[1], p_z_mm=p[2],
                settled=r["settled"], bewegt=r["bewegt"],
                abstand_p_mm="" if r["abstand_p_mm"] is None else f"{r['abstand_p_mm']:.4f}",
                verwendet=int(r["grund"] is None), grund=r["grund"] or ""))
            zeilen[-1]["datei"] = r["datei"].split(REIHE + "/")[1]
            quellen.append(dict(datei=r["datei"], bytes=len(r["_roh"]), sha256=hashlib.sha256(r["_roh"]).hexdigest()))

    (HIER / "csv").mkdir(exist_ok=True)
    for name, sp, zz in (("roboter_bilder.csv", SPALTEN, zeilen), ("roboter_quellen.csv", ["datei", "bytes", "sha256"], quellen)):
        with open(HIER / "csv" / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, sp)
            w.writeheader()
            w.writerows(zz)
    # Abweichungen der Hand-Zyklen vom eigenen Mittel (Grundlage Abbildung, Teilbild b)
    sys.path.insert(0, str(HIER))
    import roboter_kern as kern
    h = kern.serie(kern.lesen(), "hand")
    dk = h["kam"]["mean"], h["fl"]["mean"][:2]
    with open(HIER / "csv" / "roboter_rueckkehr.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["zyklus", "kam_dx_mm", "kam_dy_mm", "fl_dx_mm", "fl_dy_mm", "rp_kam_mm", "rp_fl_mm"])
        for i, (c, fl) in enumerate(h["zyklen"], 1):
            w.writerow([i, *(c - dk[0]), *(fl[:2] - dk[1]), h["kam"]["rp"], h["fl"]["rp"]])
    print(f"{len(zeilen)} Bilder, davon verwendet: {sum(z['verwendet'] for z in zeilen)}")


if __name__ == "__main__":
    main()
