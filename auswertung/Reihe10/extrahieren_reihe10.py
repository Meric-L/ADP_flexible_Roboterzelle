"""Extrahiert die Versuche der Reihe 10 aus den Rohdaten (JSON) in zwei CSV-Dateien.

Ausgabe: csv/reihe10_versuche.csv (eine Zeile je Versuch) und csv/reihe10_quellen.csv
(Pfad, Groesse und SHA-256 der gelesenen JSON-Dateien). Das Plotskript liest nur diese CSVs.
dx/dy sind im Blatt-KS (Zielblatt auf dem Tisch) und werden nie gedreht.
"""
import os
import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
REIHE = "02_use_case_reihen/main_use-case/reihe_010"
# Ordner -> (Pose, Lage). Nicht verwendet: pose1_alt_v001-010, zusatz_v061-064_nicht_verwendet
ORDNER = {
    "pose1_neu_v065-074": (1, "0grad"),
    "pose2_v011-020": (2, "0grad"),
    "pose3_v021-030": (3, "0grad"),
    "pose4_v031-040": (4, "0grad"),
    "pose5_v041-050": (5, "0grad"),
    "pose6_v051-060": (6, "0grad"),
    "pose1_180grad_v075-086": (1, "180grad"),
}
LAYER = {"coarse": 1, "precise": 2}  # Praezision des Tisches -> Layer
SPALTEN = ["versuch", "datei", "ordner", "pose", "lage", "layer", "gespeichert", "ok", "dx_mm", "dy_mm",
           "dtheta_deg", "r_mm", "zone", "tisch_x_m", "tisch_y_m", "tisch_yaw_deg", "basis_x_m",
           "basis_y_m", "basis_yaw_deg", "max_speed", "kalibrierung_id"]


def yaw(q):
    return math.degrees(2 * math.atan2(q[2], q[3]))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--daten", default=os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten"), help="Wurzel der Messdaten")
    wurzel = Path(ap.parse_args().daten).expanduser()
    basis = wurzel / REIHE

    zeilen, quellen = [], []
    for ordner, (pose, lage) in ORDNER.items():
        dateien = sorted((basis / ordner).glob("versuch_*.json"))
        if not dateien:
            sys.exit(f"Keine Versuche in {basis / ordner}")
        for pfad in dateien:
            d = json.loads(pfad.read_text(encoding="utf-8"))
            c, m = d["client"], d["messung"]
            if not m["ok"]:
                sys.exit(f"messung.ok ist nicht True: {pfad}")
            t, b = c["table"], c["baseInWorld"]
            zeilen.append(dict(
                versuch=d["versuch"], datei=pfad.name, ordner=ordner, pose=pose, lage=lage,
                layer=LAYER[t["precision"]], gespeichert=d["gespeichert"], ok=m["ok"],
                dx_mm=m["dx_mm"], dy_mm=m["dy_mm"], dtheta_deg=m["dtheta_deg"], r_mm=m["r_mm"],
                zone=m["zone"], tisch_x_m=t["pose"]["position"][0], tisch_y_m=t["pose"]["position"][1],
                tisch_yaw_deg=yaw(t["pose"]["orientation"]), basis_x_m=b["position"][0],
                basis_y_m=b["position"][1], basis_yaw_deg=yaw(b["orientation"]),
                max_speed=c["speeds"]["maxSpeed"],
                kalibrierung_id=d["pi"]["calibration"]["content"]["calibrationId"]))
            roh = pfad.read_bytes()
            quellen.append(dict(datei=str(pfad.relative_to(wurzel)), bytes=len(roh),
                                sha256=hashlib.sha256(roh).hexdigest(), gespeichert=d["gespeichert"]))

    zeilen.sort(key=lambda r: (r["pose"], r["lage"], r["gespeichert"]))
    anzahl = {}
    for r in zeilen:
        k = (r["pose"], r["lage"], r["layer"])
        anzahl[k] = anzahl.get(k, 0) + 1
    if any(n != 5 for n in anzahl.values()) or len(anzahl) != 14:
        sys.exit(f"Je (pose, lage, layer) werden genau 5 Versuche erwartet, gefunden: {anzahl}")

    (HIER / "csv").mkdir(exist_ok=True)
    with open(HIER / "csv/reihe10_versuche.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, SPALTEN)
        w.writeheader()
        w.writerows(zeilen)
    with open(HIER / "csv/reihe10_quellen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["datei", "bytes", "sha256", "gespeichert"])
        w.writeheader()
        w.writerows(sorted(quellen, key=lambda r: r["datei"]))
    print(f"{len(zeilen)} Versuche geschrieben")
    for (pose, lage, layer), n in sorted(anzahl.items()):
        print(f"  Pose {pose} {lage} Layer {layer}: {n}")


if __name__ == "__main__":
    main()
