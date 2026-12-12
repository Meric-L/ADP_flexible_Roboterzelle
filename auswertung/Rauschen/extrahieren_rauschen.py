"""Extrahiert Bild- und Positionsrauschen aus den Rohdaten (PNG/JSON) in zwei CSV-Dateien.
Detektor, Pose und Kalibrierung kommen aus dem Paket tagloc des laufenden Systems (--adp-src).

Ausgabe: rauschen_pixel.csv (zeitliches Pixelrauschen) und rauschen_position.csv
(Merkmale je Bild und Gruppe). Das Plotskript liest nur diese CSVs.
"""
import os
import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HIER = Path(__file__).resolve().parent
KAM_DECKE = "cam_ceiling"
KAM_HAND = "cam_flange"
SERIE_DECKE = "LV1_Messrauschen/lauf_001"
SERIE_HAND = "LV2_Messrauschen/lauf_003"
GRENZEN = np.arange(0, 257, 16)  # 16 Klassen der Breite 16
ERWARTETE_TAGS = {1, 3, 583, 584, 585, 586}  # alle anderen Ids (z. B. ein einzelnes Tag 2) ignorieren

def tag_groesse_mm(tag_id):
    """Welt-Tags 583-586 sind 200 mm gross, alle anderen 80 mm."""
    return 200.0 if 583 <= tag_id <= 586 else 80.0


def welford_gruppe(bilder):
    """Pixelweise Mittel/Varianz ueber die Bilder (Welford), plus Saettigungsmaske."""
    n = 0
    mittel = m2 = sat = None
    for pfad in bilder:
        g = cv2.imread(str(pfad), cv2.IMREAD_GRAYSCALE)
        if g is None:
            raise RuntimeError(f"Bild nicht lesbar: {pfad}")
        x = g.astype(np.float64)
        if n == 0:
            mittel = np.zeros_like(x)
            m2 = np.zeros_like(x)
            sat = np.zeros(g.shape, bool)
        n += 1
        d = x - mittel
        mittel += d / n
        m2 += d * (x - mittel)
        sat |= (g == 0) | (g == 255)
    return n, mittel, m2 / (n - 1), sat


def pixel_zeilen(layer, kamera, serie, gruppe, bilder):
    n, mittel, var, sat = welford_gruppe(bilder)
    ok = ~sat
    m = mittel[ok]
    s2 = var[ok]
    n_sat = int(sat.sum())

    def zeile(von, bis, sel):
        v = s2[sel]
        if v.size == 0:
            return None
        s = np.sqrt(v)
        return [layer, kamera, serie, gruppe, n, von, bis, int(v.size),
                f"{np.sqrt(v.mean()):.6f}", f"{np.median(s):.6f}", f"{np.percentile(s, 95):.6f}", n_sat]

    zeilen = []
    for lo, hi in zip(GRENZEN[:-1], GRENZEN[1:]):
        z = zeile(int(lo), int(hi), (m >= lo) & (m < hi))
        if z:
            zeilen.append(z)
    gesamt = zeile(0, 256, np.ones(m.shape, bool))
    zeilen.append(gesamt)
    print(f"  {gruppe}: {n} Bilder, {n_sat} gesaettigte Pixel, sigma_rms = {gesamt[8]}")
    return zeilen


def system_importieren(adp_src):
    """Importiert Detektor, Pose und Kalibrierung aus dem Paket tagloc des laufenden Systems."""
    sys.path.insert(0, str(Path(adp_src).expanduser()))
    global build_detector, estimate_tag_pose, load_calibration
    from tagloc.calibration import load_calibration
    from tagloc.detector import build_detector
    from tagloc.pose import estimate_tag_pose


def tag_zeilen(layer, kamera, serie, gruppe, bild, obs, pose, s_mm):
    """4 Eckzeilen + 1 Tagmitte-Zeile je Tag und Bild."""
    kopf = [layer, kamera, serie, gruppe, bild, obs.tag_id]
    zeilen = []
    for k, (u, v) in enumerate(obs.corners):
        zeilen.append(kopf + [f"tag_{obs.tag_id}_ecke_{k}", "ecke", s_mm, u, v, "", "", "", "", "", "tagloc"])
    cu, cv = obs.center()
    t = pose.pose_cam_tag[:3, 3] * 1000.0
    zeilen.append(kopf + [f"tag_{obs.tag_id}", "tagmitte", s_mm, cu, cv, t[0], t[1], t[2],
                          pose.reprojection_error_px, obs.side_length_px() / s_mm, "tagloc"])
    return zeilen


def decke_zeilen(daten, kalib_pfad):
    kal = load_calibration(Path(kalib_pfad))
    ordner = Path(daten) / "03_messkette" / "LV1_Messrauschen" / "lauf_001"
    bilder = sorted(ordner.glob("*.png"))
    if not bilder:
        sys.exit(f"keine Bilder in {ordner}")
    print(f"Layer 1: {len(bilder)} Bilder in {ordner}")
    pix = pixel_zeilen(1, KAM_DECKE, SERIE_DECKE, "statisch", bilder)

    # Detektor wie die Voreinstellung cam_ceiling in vision_server/server.py des Messstands (3165885):
    # KEINE Subpixel-Ecken, nur Abtastraster 8
    det = build_detector("tag36h11", "aruco", subpixel_corner_refinement=False,
                         detector_parameters={"perspectiveRemovePixelPerCell": 8})
    pos, zaehler = [], {}
    for i, pfad in enumerate(bilder, 1):
        g = cv2.imread(str(pfad), cv2.IMREAD_GRAYSCALE)
        if i == 1 and tuple(kal.image_size) != (g.shape[1], g.shape[0]):
            sys.exit(f"Kalibrierung imageSize {kal.image_size} passt nicht zu Bild {g.shape[::-1]}")
        for obs in det.detect(g):
            if obs.tag_id not in ERWARTETE_TAGS:
                continue
            s_mm = tag_groesse_mm(obs.tag_id)
            pose = estimate_tag_pose(obs, s_mm / 1000.0, kal)
            pos += tag_zeilen(1, KAM_DECKE, SERIE_DECKE, "statisch", i, obs, pose, s_mm)
            zaehler[obs.tag_id] = zaehler.get(obs.tag_id, 0) + 1
    print("  Tags (Bilder je Tag):", dict(sorted(zaehler.items())))
    return pix, pos


def hand_zeilen(daten):
    ordner = Path(daten) / "03_messkette" / "LV2_Messrauschen" / "lauf_003"
    jsons = sorted(ordner.glob("r_*.json"))
    if not jsons:
        sys.exit(f"keine Daten in {ordner}")
    print(f"Layer 2: {len(jsons)} Bilder in {ordner}")
    liste = []  # (Index, png), eine Roboterstellung
    kal_dokumente = {}
    for jp in jsons:
        j = json.loads(jp.read_text())
        liste.append((int(j["index"]), jp.with_suffix(".png")))
        kal = j["pi"]["calibration"]["content"]
        kal_dokumente[kal["calibrationId"]] = kal
        ap = j["pi"]["apriltag"]
        assert ap["detector_backend"] == "aruco" and not ap["detector_parameters"] and ap["tag_size_m"] == 0.08
    if len(kal_dokumente) != 1:
        sys.exit(f"mehrere Kalibrierungen im Lauf: {list(kal_dokumente)}")
    kal_id, kal_doc = next(iter(kal_dokumente.items()))
    with tempfile.TemporaryDirectory() as tmp:
        pfad = Path(tmp) / "cam_flange.json"
        pfad.write_text(json.dumps(kal_doc))
        kal = load_calibration(pfad)
    print(f"  Kalibrierung des Pi: {kal_id} ({kal.model})")
    liste.sort()

    # Detektor wie die Voreinstellung cam_flange in vision_server/server.py (keine detector_parameters)
    det = build_detector("tag36h11", "aruco", subpixel_corner_refinement=True,
                         corner_refinement_method="subpix")
    s_mm = 80.0
    name = "statisch"
    pix = pixel_zeilen(2, KAM_HAND, SERIE_HAND, name, [p for _, p in liste])
    pos, ids = [], {}
    for k, (idx, png) in enumerate(liste):
        g = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
        if k == 0 and tuple(kal.image_size) != (g.shape[1], g.shape[0]):
            sys.exit(f"Kalibrierung imageSize {kal.image_size} passt nicht zu Bild {g.shape[::-1]}")
        for obs in det.detect(g):
            pose = estimate_tag_pose(obs, s_mm / 1000.0, kal)
            pos += tag_zeilen(2, KAM_HAND, SERIE_HAND, name, idx, obs, pose, s_mm)
            ids[obs.tag_id] = ids.get(obs.tag_id, 0) + 1
    print(f"  {name}: {len(liste)} Bilder; Tag-IDs (Detektionen):", ids)
    return pix, pos


def schreiben(pfad, kopf, zeilen):
    with open(pfad, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(kopf)
        w.writerows(zeilen)
    print(f"{pfad}: {len(zeilen)} Zeilen")


def quellen_schreiben(pfad, daten, muster):
    """Quellen-CSV: jede eingelesene Rohdatei mit Bytes und sha256 (Pfad relativ zu messdaten/)."""
    import hashlib
    dateien = sorted({f for m in muster for f in daten.glob(m) if f.is_file()})
    with open(pfad, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["datei", "bytes", "sha256"])
        for d in dateien:
            w.writerow([d.relative_to(daten).as_posix(), d.stat().st_size, hashlib.sha256(d.read_bytes()).hexdigest()])
    print(f"{pfad}: {len(dateien)} Rohdateien")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--daten", default=os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten"))
    p.add_argument("--kalibrierung-decke",
                   default=str(HIER / "systemcode_3165885" / "data" / "calibration" / "cam_ceiling.json"))
    p.add_argument("--adp-src", default=str(HIER / "systemcode_3165885" / "src"),
                   help="src-Ordner des Messstand-Systems (Paket tagloc, Branch handauge-schachbrett-offline, 3165885)")
    p.add_argument("--out", default=str(HIER / "csv"))
    a = p.parse_args()
    daten = Path(a.daten).expanduser()
    system_importieren(a.adp_src)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    p1, q1 = decke_zeilen(daten, a.kalibrierung_decke)
    p2, q2 = hand_zeilen(daten)
    schreiben(out / "rauschen_pixel.csv",
              ["layer", "kamera", "serie", "gruppe", "n_bilder", "grau_von", "grau_bis", "n_pixel",
               "sigma_rms", "sigma_median", "sigma_p95", "n_gesaettigt"], p1 + p2)
    schreiben(out / "rauschen_position.csv",
              ["layer", "kamera", "serie", "gruppe", "bild", "tag_id", "merkmal", "art", "groesse_mm", "u_px", "v_px",
               "x_mm", "y_mm", "z_mm", "reproj_px", "px_pro_mm", "quelle"], q1 + q2)

    quellen_schreiben(out / "rauschen_quellen.csv", daten, ["03_messkette/LV1_Messrauschen/lauf_001/*.png", "03_messkette/LV2_Messrauschen/lauf_003/r_*.json", "03_messkette/LV2_Messrauschen/lauf_003/r_*.png"])


if __name__ == "__main__":
    main()
