"""Extrahiert die Kantensuche beim Einmessen eines Tags (Anhang G) aus einer Rohaufnahme der Handkamera in CSV-Dateien.

Rohdaten: messdaten/Anhang_D_Tag_einmessen/cam_flange_*.png (Handkamera D415, 1920x1080, 14.12.2026, Tag 3 auf
der Aluprofil-Tischplatte, Abstand ca. 25 cm). Verwendet wird ein Bild (BILD), die anderen drei sind gleichwertig.

Ablauf mit dem Systemcode aus src/ dieses Repos (keine Kopie):
  Tag-Erkennung   tagloc.detector.build_detector, Preset cam_flange aus vision_server/server.py
                  (cv2.aruco, tag36h11, Subpixel-Ecken "subpix"), Tag-Größe 80 mm
  Tag-Pose        tagloc.pose.estimate_tag_pose
  Kantensuche     tagloc.reference_edges.measure_reference_lines (wie MeasureTagReference), mit debug-Liste
Kalibrierung: data/calibration/cam_flange.json (cam_flange@2026-11-10T10:41:51Z-offline).

Die Bezugskanten sind hier direkt im Tag-KS angegeben (Modul-KS = Tag-KS, Startwert T_Modul,Tag = Einheit), weil für
die Aufnahme kein Katalogeintrag vorliegt. Abgelesen liegen sie bei Vorderkante y = -50 mm und Seitenkante x = -46 mm
(Kantenhöhe = Tag-Ebene). Damit die Korrektur in der Abbildung sichtbar ist, ist der Startwert bewusst versetzt, wie
ein von Hand gemessener Katalogwert: Vorderkante 4 mm weiter vorn, Seitenkante 4 mm weiter links und um 1 Grad
gedreht. Die Suche selbst läuft unverändert (Suchband +-15 mm).

Ausgabe:
  csv/tag_einmessen_geometrie.csv  Pixelkoordinaten (Rohbild) aller gezeichneten Elemente:
                                   element = tag_ecke | erwartet | suchband | kandidat | kantenpunkt | verworfen | gefunden
                                   suchband   = Umriss des Suchbereichs (Querprofile +- bandPx entlang der Normalen)
                                   kandidat   = alle Gradientenmaxima in den Querprofilen (edgePointsPx)
                                   kantenpunkt = Inlier der gewählten RANSAC-Hypothese
                                   verworfen  = Ausgleichsgerade der übrigen RANSAC-Hypothesen über ihre Inlier
                                                (Endpunkte = äußerste Inlier), Spalte hypothese = Rang
  csv/tag_einmessen_kanten.csv     je Kante: gefunden, mehrdeutig, Versatz in mm, Winkel in Grad, Stützlänge,
                                   Restfehler, Kontrast, Kandidaten
  csv/tag_einmessen_quellen.csv    Datei (relativ zu messdaten/), Bytes, sha256 (Rohbild und Kalibrierung)

Das Plotskript liest nur diese CSVs (das Foto selbst über den Pfad aus der Quellen-CSV, mit sha256-Prüfung).
"""
import argparse
import csv
import hashlib
import os
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
CSV = HIER / "csv"
ORDNER = "Anhang_D_Tag_einmessen"
BILD = "cam_flange_20261214-151343.png"
TAG_ID = 3
TAG_GROESSE_M = 0.080
KALIB_ID = "cam_flange@2026-11-10T10:41:51Z-offline"

# Bezugskanten im Tag-KS (m): Start, Ende. Länger als sichtbar; die Suche beschneidet auf den Bildbereich.
KANTEN = {
    "Vorderkante": ((0.060, -0.054, 0.0), (0.200, -0.054, 0.0)),
    "Seitenkante": ((-0.050, 0.050, 0.0), (-0.050 - 0.070 * np.tan(np.radians(1.0)), 0.120, 0.0)),
}


def sha256(pfad):
    return hashlib.sha256(Path(pfad).read_bytes()).hexdigest()


def schreiben(name, kopf, zeilen):
    CSV.mkdir(exist_ok=True)
    with open(CSV / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(kopf)
        w.writerows(zeilen)
    print(f"geschrieben: csv/{name} ({len(zeilen)} Zeilen)")


def f3(x):
    return "" if x is None else f"{x:.3f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--daten", default=os.path.expanduser(os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten")),
                    help="Rohdatenpfad (messdaten/)")
    ap.add_argument("--adp-src", default=str(HIER.parents[1] / "src"), help="src/ dieses Repos (Systemcode)")
    a = ap.parse_args()
    D = Path(a.daten)
    sys.path.insert(0, a.adp_src)
    import cv2
    from tagloc.calibration import load_calibration
    from tagloc.detector import build_detector
    from tagloc.geometry import identity
    from tagloc.pose import estimate_tag_pose
    from tagloc.reference_edges import ReferenceLine, measure_reference_lines

    kalib_pfad = HIER.parents[1] / "data" / "calibration" / "cam_flange.json"
    kalib = load_calibration(kalib_pfad)
    assert kalib.calibration_id == KALIB_ID, kalib.calibration_id

    bild_pfad = D / ORDNER / BILD
    grau = cv2.imread(str(bild_pfad), cv2.IMREAD_GRAYSCALE)
    detektor = build_detector("tag36h11", backend="aruco", subpixel_corner_refinement=True,
                              corner_refinement_method="subpix")
    obs = [o for o in detektor.detect(grau) if o.tag_id == TAG_ID]
    assert len(obs) == 1, f"Tag {TAG_ID} nicht eindeutig erkannt"
    tag = estimate_tag_pose(obs[0], TAG_GROESSE_M, kalib)
    print(f"Tag {TAG_ID}: Abstand {np.linalg.norm(tag.pose_cam_tag[:3, 3]) * 1000:.1f} mm, "
          f"Reprojektionsfehler {tag.reprojection_error_px:.3f} px")

    linien = [ReferenceLine(n, np.array(s), np.array(e)) for n, (s, e) in KANTEN.items()]
    debug = []
    messungen = measure_reference_lines(grau, kalib, tag.pose_cam_tag, identity(), linien,
                                        tag_size_m=TAG_GROESSE_M, debug=debug)

    geo = []
    for i, (u, v) in enumerate(np.asarray(obs[0].corners, dtype=float).reshape(-1, 2)):
        geo.append(["tag_ecke", "", i, f3(u), f3(v)])
    for eintrag in debug:
        name = eintrag.get("id")
        if name == "_tag":
            continue
        for i, (u, v) in enumerate(eintrag.get("guessPx") or []):
            geo.append(["erwartet", name, i, f3(u), f3(v)])
        pos = np.asarray(eintrag.get("profilesPx") or [], dtype=float).reshape(-1, 2)
        nor = np.asarray(eintrag.get("normalsPx") or [], dtype=float).reshape(-1, 2)
        band = float(eintrag.get("bandPx") or 0.0)
        if len(pos) >= 2 and len(pos) == len(nor) and band > 0:
            umriss = np.vstack([pos + band * nor, (pos - band * nor)[::-1]])
            for i, (u, v) in enumerate(umriss):
                geo.append(["suchband", name, i, f3(u), f3(v)])
        for i, (u, v) in enumerate(eintrag.get("edgePointsPx") or []):
            geo.append(["kandidat", name, i, f3(u), f3(v)])
        for rang, k in enumerate(eintrag.get("candidates") or []):
            inl = np.asarray(k.get("inliersPx") or [], dtype=float).reshape(-1, 2)
            if k.get("chosen"):
                for i, (u, v) in enumerate(inl):
                    geo.append(["kantenpunkt", name, i, f3(u), f3(v)])
            elif len(inl) >= 2:
                mitte = inl.mean(axis=0)
                richtung = np.linalg.svd(inl - mitte)[2][0]
                t = (inl - mitte) @ richtung
                for i, tt in enumerate((t.min(), t.max())):
                    u, v = mitte + tt * richtung
                    geo.append([f"verworfen{rang}", name, i, f3(u), f3(v)])
        for i, (u, v) in enumerate(eintrag.get("measuredPolyPx") or eintrag.get("measuredPx") or []):
            geo.append(["gefunden", name, i, f3(u), f3(v)])
    schreiben("tag_einmessen_geometrie.csv", ["element", "kante", "index", "u_px", "v_px"], geo)

    kanten = []
    for m in messungen:
        print(f"{m.id}: gefunden={m.found} mehrdeutig={m.ambiguous} "
              f"Versatz={None if m.offset_m is None else m.offset_m * 1000:.2f} mm Winkel={m.angle_deg:.2f} Grad "
              f"Stuetze={m.support_px:.0f} px Rest={m.residual_px:.2f} px")
        kanten.append([m.id, int(m.found), int(m.ambiguous),
                       f3(None if m.offset_m is None else m.offset_m * 1000), f3(m.angle_deg),
                       f3(m.support_px), f3(m.residual_px), f3(m.contrast), m.candidates])
    schreiben("tag_einmessen_kanten.csv",
              ["kante", "gefunden", "mehrdeutig", "versatz_mm", "winkel_grad", "stuetze_px", "rest_px",
               "kontrast", "kandidaten"], kanten)

    quellen = [[f"{ORDNER}/{BILD}", bild_pfad.stat().st_size, sha256(bild_pfad)],
               [f"(repo) data/calibration/cam_flange.json", kalib_pfad.stat().st_size, sha256(kalib_pfad)]]
    schreiben("tag_einmessen_quellen.csv", ["datei", "bytes", "sha256"], quellen)


if __name__ == "__main__":
    main()
