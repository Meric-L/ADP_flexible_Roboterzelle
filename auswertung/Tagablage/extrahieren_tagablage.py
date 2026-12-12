"""Ablage direkt auf Tag 3 gegen Ablage auf der Zielscheibe (Layer 2, gleiche Sitzungen).

Liest die Use-Case-Versuche mit place.source == "tag" und der Hand-Kalibrierung
cam_flange@2026-11-10T10:41:51Z-offline. Die Pi-Auswertung findet dort keine Blattmarker; die Abweichung wird
deshalb aus dem Kontrollfoto bestimmt:
  - Tag 3 mit dem Systemdetektor (tagloc, tag36h11), Pose per solvePnP (IPPE) mit Kantenlaenge aus pi.apriltag.tag_size_m;
  - Wuerfelmarker (ArUco DICT_4X4_50, Id 10, wie in der Pi-Auswertung) im Bild, Mitte = Schnitt der Diagonalen;
  - Sehstrahl zur Markermitte geschnitten mit der Wuerfeloberseite (client.cubeSizeM ueber der Tagebene).
Ergebnis: Lage der Wuerfelmitte zur Tagmitte im Tag-KS (x rechts, y unten im Tagbild), in mm, und Verdrehung (mod 90 Grad).

Reihe 12 (07.12.2026): Die Pi-Auswertung misst dort selbst gegen den Tag; ihre Werte stehen als pi_* zur Gegenprobe daneben.

Zum Vergleich: die Ablagen auf der Zielscheibe (place.source == "centre", Layer 2 = precise) derselben Ordner und Tage,
Werte r/dx/dy direkt aus der Pi-Auswertung (messung.r_mm usw.).

Bewertet wird r aus der Pi-Auswertung, wo sie vorliegt (Zielscheibe, Reihe 12), sonst aus der eigenen Fotomessung
(Spalte methode). Schreibt csv/tagablage.csv, csv/tagablage_kennwerte.csv und csv/tagablage_quellen.csv.
"""
import os
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HIER = Path(__file__).resolve().parent
KALIB_ID = "cam_flange@2026-11-10T10:41:51Z-offline"
ORDNER = ["02_use_case_reihen/rwg_branch/reihe_005", "02_use_case_reihen/main_use-case/reihe_001",
          "02_use_case_reihen/main_use-case/reihe_010/zusatz_v061-064_nicht_verwendet",
          "02_use_case_reihen/main_use-case/reihe_012"]
WUERFEL_MARKER = 10
TAG = 3


def wuerfel_auf_tag(bild, d, det, K, D):
    """Wuerfelmitte zur Tagmitte in mm und Verdrehung in Grad, oder (None, Grund)."""
    tags = {o.tag_id: np.array(o.corners, float) for o in det.detect(bild)}
    if TAG not in tags:
        return None, "Tag 3 nicht erkannt"
    aruco = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
    ecken, ids, _ = aruco.detectMarkers(bild)
    wuerfel = None
    if ids is not None:
        for e, i in zip(ecken, ids.ravel()):
            if i == WUERFEL_MARKER:
                wuerfel = e.reshape(4, 2).astype(float)
    if wuerfel is None:
        return None, "Wuerfelmarker nicht erkannt"
    s = d["pi"]["apriltag"]["tag_size_m"]
    h = d["client"]["cubeSizeM"]
    # Tagecken im Uhrzeigersinn ab oben links; Tag-KS x rechts, y unten, z von der Kamera weg.
    obj = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], float) * s / 2
    ok, rv, tv = cv2.solvePnP(obj, tags[TAG], K, D, flags=cv2.SOLVEPNP_IPPE)
    if not ok:
        return None, "solvePnP fehlgeschlagen"
    R, _ = cv2.Rodrigues(rv)
    kamera = -R.T @ tv.ravel()
    n = cv2.undistortPoints(wuerfel.reshape(-1, 1, 2), K, D).reshape(-1, 2)

    def auf_oberseite(q):
        r = R.T @ np.append(q, 1.0)
        return kamera + (-h - kamera[2]) / r[2] * r

    hom = lambda a: np.append(a, 1.0)
    m = np.cross(np.cross(hom(n[0]), hom(n[2])), np.cross(hom(n[1]), hom(n[3])))
    mitte = auf_oberseite(m[:2] / m[2])
    p0, p1 = auf_oberseite(n[0]), auf_oberseite(n[1])
    gier = (np.degrees(np.arctan2(p1[1] - p0[1], p1[0] - p0[0])) + 45) % 90 - 45
    return dict(dx_mm=mitte[0] * 1000, dy_mm=mitte[1] * 1000, r_mm=np.hypot(mitte[0], mitte[1]) * 1000,
                dtheta_deg=gier, kamerahoehe_mm=-kamera[2] * 1000), ""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--daten", default=os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten"))
    p.add_argument("--adp-src", default=str(HIER.parent / "Rauschen" / "systemcode_3165885" / "src"))
    p.add_argument("--out", default=str(HIER / "csv"))
    a = p.parse_args()
    daten = Path(a.daten).expanduser()
    sys.path.insert(0, str(Path(a.adp_src).expanduser()))
    from tagloc.calibration import load_calibration
    from tagloc.detector import build_detector
    kal = load_calibration(Path(a.adp_src).expanduser().parent / "data" / "calibration" / "cam_flange.json")
    K = np.asarray(kal.camera_matrix, float)
    D = np.asarray(kal.distortion, float).ravel()
    det = build_detector("tag36h11")

    zeilen, quellen = [], []
    for o in ORDNER:
        for f in sorted((daten / o).glob("versuch_*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            c = d.get("client", {})
            quelle = (c.get("place") or {}).get("source")
            if c.get("runKind") != "place" or c.get("plan", {}).get("precision") != "precise":
                continue
            if quelle not in ("tag", "centre") or KALIB_ID not in json.dumps(d):
                continue
            z = dict(ordner=o, datei=f.name, gespeichert=d["gespeichert"], tag=d["gespeichert"][:10], ziel=quelle)
            if quelle == "tag":
                png = f.with_suffix(".png")
                quellen.append(png)
                bild = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
                werte, grund = wuerfel_auf_tag(bild, d, det, K, D)
                m = d.get("messung") or {}
                if m.get("ok"):  # neuere Pi-Auswertung (Reihe 12) misst selbst gegen den Tag: Gegenprobe
                    z.update(pi_dx_mm=m["dx_mm"], pi_dy_mm=m["dy_mm"], pi_r_mm=m["r_mm"], pi_dtheta_deg=m["dtheta_deg"])
            else:
                m = d.get("messung") or {}
                werte, grund = (dict(dx_mm=m["dx_mm"], dy_mm=m["dy_mm"], r_mm=m["r_mm"], dtheta_deg=m["dtheta_deg"],
                                     kamerahoehe_mm=m.get("camera_height_mm")), "") if m.get("ok") else (None, m.get("grund", ""))
            quellen.append(f)
            z.update(werte or {})
            # Bewerteter Abstand: Pi-Auswertung, wo vorhanden (Zielscheibe, Reihe 12), sonst eigene Fotomessung.
            if quelle == "centre":
                z["methode"], z["r_bewertet_mm"] = "pi", (werte or {}).get("r_mm")
            elif "pi_r_mm" in z:
                z["methode"], z["r_bewertet_mm"] = "pi", z["pi_r_mm"]
            else:
                z["methode"], z["r_bewertet_mm"] = "foto", (werte or {}).get("r_mm")
            if werte is None:
                z["methode"], z["r_bewertet_mm"] = "", None
            z["gueltig"] = int(werte is not None)
            z["grund"] = grund
            zeilen.append(z)
            print(z)

    out = Path(a.out)
    out.mkdir(exist_ok=True)
    felder = ["ordner", "datei", "gespeichert", "tag", "ziel", "gueltig", "grund", "dx_mm", "dy_mm", "r_mm",
              "dtheta_deg", "kamerahoehe_mm", "pi_dx_mm", "pi_dy_mm", "pi_r_mm", "pi_dtheta_deg", "methode", "r_bewertet_mm"]
    with open(out / "tagablage.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=felder)
        w.writeheader()
        for z in zeilen:
            w.writerow({k: (f"{z[k]:.3f}" if isinstance(z.get(k), float) else z.get(k, "")) for k in felder})
    with open(out / "tagablage_kennwerte.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["ziel", "n", "min_mm", "median_mm", "mittel_mm", "max_mm", "n_foto", "n_pi"])
        for ziel in ("tag", "centre"):
            r = np.array([z["r_bewertet_mm"] for z in zeilen if z["ziel"] == ziel and z["gueltig"]], float)
            meth = [z["methode"] for z in zeilen if z["ziel"] == ziel and z["gueltig"]]
            w.writerow([ziel, len(r), f"{r.min():.2f}", f"{np.median(r):.2f}", f"{r.mean():.2f}", f"{r.max():.2f}",
                        meth.count("foto"), meth.count("pi")])
            print(ziel, len(r), r.min(), np.median(r), r.max())
    with open(out / "tagablage_quellen.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["datei", "bytes", "sha256"])
        for q in quellen:
            w.writerow([q.relative_to(daten).as_posix(), q.stat().st_size, hashlib.sha256(q.read_bytes()).hexdigest()])


if __name__ == "__main__":
    main()
