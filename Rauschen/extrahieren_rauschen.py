"""Extrahiert Bild- und Positionsrauschen aus den Rohdaten (PNG/JSON) in zwei CSV-Dateien.

Ausgabe: rauschen_pixel.csv (zeitliches Pixelrauschen) und rauschen_position.csv
(Merkmale je Bild und Gruppe). Das Plotskript liest nur diese CSVs.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HIER = Path(__file__).resolve().parent
KAM_DECKE = "cam_ceiling"
KAM_HAND = "cam_flange"
SERIE_DECKE = "LV1_Messrauschen/lauf_001"
SERIE_HAND = "2026-11-26_120133_kinematik"
GRENZEN = np.arange(0, 257, 16)  # 16 Klassen der Breite 16

# Gemessenes Brett (Nennmass im JSON: 25 / 18,5 mm). Fuer das Pixelrauschen ohne Belang.
CHARUCO_QUADRAT_MM = 24.982
CHARUCO_MARKER_MM = 18.487


def tag_groesse_mm(tag_id):
    """Welt-Tags 583-586 sind 200 mm gross, alle anderen 80 mm."""
    return 200.0 if 583 <= tag_id <= 586 else 80.0


# Eckenreihenfolge: pupil_apriltags liefert die Ecken im Bild gegen den Uhrzeigersinn
# (links unten, rechts unten, rechts oben, links oben; y nach unten). IPPE_SQUARE erwartet
# (-s/2,s/2),(s/2,s/2),(s/2,-s/2),(-s/2,-s/2) als Ecken im Uhrzeigersinn. Welche
# Objektpunkt-Ordnung passt, wird je Tag per z>0 und Reprojektionsfehler gewaehlt.
OBJ_FORMEN = {
    "A": lambda s: np.array([[-s, -s, 0], [s, -s, 0], [s, s, 0], [-s, s, 0]], np.float64) / 2,
    "B": lambda s: np.array([[-s, s, 0], [s, s, 0], [s, -s, 0], [-s, -s, 0]], np.float64) / 2,
}
ORDNUNG_STATS = {}
ERWARTETE_TAGS = {1, 3, 583, 585, 586}
_DETEKTOR = []  # Detektor am Leben halten: sein Destruktor stuerzt in pupil_apriltags ab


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


def ordnung_waehlen(pts_u, K, s):
    """Probiert beide Objektpunkt-Ordnungen, nimmt die mit z>0 und kleinstem Reprojektionsfehler."""
    beste = None
    for name, f in OBJ_FORMEN.items():
        obj = f(s)
        ok, rvec, tvec = cv2.solvePnP(obj, pts_u, K, None, flags=cv2.SOLVEPNP_IPPE_SQUARE)
        if not ok:
            continue
        proj, _ = cv2.projectPoints(obj, rvec, tvec, K, None)
        err = float(np.sqrt(np.mean(np.sum((proj.reshape(-1, 2) - pts_u) ** 2, axis=1))))
        if tvec[2, 0] > 0 and (beste is None or err < beste[0]):
            beste = (err, name, tvec.reshape(3))
    return beste


def decke_zeilen(daten, kalib_pfad):
    import pupil_apriltags
    kal = json.loads(Path(kalib_pfad).read_text())
    K = np.array(kal["cameraMatrix"], np.float64)
    D = np.array(kal["distortionCoefficients"], np.float64).reshape(-1, 1)
    ordner = Path(daten) / "03_messkette" / "LV1_Messrauschen" / "lauf_001"
    bilder = sorted(ordner.glob("*.png"))
    if not bilder:
        sys.exit(f"keine Bilder in {ordner}")
    print(f"Layer 1: {len(bilder)} Bilder in {ordner}")
    pix = pixel_zeilen(1, KAM_DECKE, SERIE_DECKE, "statisch", bilder)

    det = pupil_apriltags.Detector(families="tag36h11", quad_decimate=1.0, refine_edges=True, nthreads=4)
    _DETEKTOR.append(det)
    pos = []
    zaehler = {}
    for i, pfad in enumerate(bilder, 1):
        g = cv2.imread(str(pfad), cv2.IMREAD_GRAYSCALE)
        if i == 1 and list(kal["imageSize"]) != [g.shape[1], g.shape[0]]:
            sys.exit(f"Kalibrierung imageSize {kal['imageSize']} passt nicht zu Bild {g.shape[::-1]}")
        besser = {}  # je erwartetem Tag nur die sicherste Detektion
        for t in det.detect(g):
            if int(t.tag_id) in ERWARTETE_TAGS and (
                    t.tag_id not in besser or t.decision_margin > besser[t.tag_id].decision_margin):
                besser[t.tag_id] = t
        for t in besser.values():
            tid = int(t.tag_id)
            s = tag_groesse_mm(tid)
            c = t.corners.astype(np.float64)
            kopf = [1, KAM_DECKE, SERIE_DECKE, "statisch", i]
            for k in range(4):
                pos.append(kopf + [f"tag_{tid}_ecke_{k}", "ecke", s, c[k, 0], c[k, 1], "", "", "", "", "", "eigen"])
            u = cv2.fisheye.undistortPoints(c.reshape(-1, 1, 2), K, D, P=K).reshape(-1, 2)
            res = ordnung_waehlen(u, K, s)
            if res is None:
                print(f"  Bild {i}: Tag {tid} PnP fehlgeschlagen")
                continue
            err, name, tv = res
            ORDNUNG_STATS.setdefault(tid, []).append((name, err, tv[2]))
            kant = np.mean([np.linalg.norm(c[k] - c[(k + 1) % 4]) for k in range(4)])
            pos.append(kopf + [f"tag_{tid}", "tagmitte", s, t.center[0], t.center[1],
                               tv[0], tv[1], tv[2], kant / s, "", "eigen"])
            zaehler[tid] = zaehler.get(tid, 0) + 1
    print("  Tags (Bilder je Tag):", dict(sorted(zaehler.items())))
    for tid, lst in sorted(ORDNUNG_STATS.items()):
        namen = sorted({a for a, _, _ in lst})
        print(f"  Tag {tid}: Ordnung {namen}, Reproj. RMS {np.mean([b for _, b, _ in lst]):.3f} px, "
              f"z = {np.mean([c for _, _, c in lst]):.0f} mm")
    return pix, pos


def hand_zeilen(daten):
    ordner = (Path(daten) / "01_roboter_wiederholgenauigkeit" / "rohdaten"
              / "2026-11-26_120133_kinematik" / "02_rauschen")
    jsons = sorted(ordner.glob("r_*.json"))
    if not jsons:
        sys.exit(f"keine Daten in {ordner}")
    print(f"Layer 2: {len(jsons)} Bilder in {ordner}")
    gruppen = {}  # Gelenkpose -> Liste (Index, json, png)
    for jp in jsons:
        j = json.loads(jp.read_text())
        key = tuple(round(v, 3) for v in j["client"]["target"]["joints"])
        gruppen.setdefault(key, []).append((int(j["index"]), j, jp.with_suffix(".png")))
    geordnet = sorted(gruppen.values(), key=lambda lst: min(x[0] for x in lst))

    b = json.loads(jsons[0].read_text())["client"]["board"]
    wb = cv2.aruco.CharucoBoard((b["cols"], b["rows"]), CHARUCO_QUADRAT_MM, CHARUCO_MARKER_MM,
                                cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, b["dictionary"])))
    wb.setLegacyPattern(bool(b.get("legacyPattern", False)))
    det = cv2.aruco.CharucoDetector(wb)

    pix, pos = [], []
    for gi, liste in enumerate(geordnet, 1):
        name = f"pose_{gi}"
        liste.sort(key=lambda x: x[0])
        gut = []
        for idx, j, png in liste:
            if j["messung"].get("ok"):
                gut.append((idx, j, png))
            else:
                print(f"  Hinweis: {png.name} messung.ok = false, uebersprungen")
        pix += pixel_zeilen(2, KAM_HAND, SERIE_HAND, name, [p for _, _, p in gut])
        nmerk = 0
        for idx, j, png in gut:
            m = j["messung"]
            g = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
            kopf = [2, KAM_HAND, SERIE_HAND, name, idx]
            ecken, ids, _, _ = det.detectBoard(g)
            if ids is not None:
                for c, cid in zip(ecken.reshape(-1, 2), ids.ravel()):
                    pos.append(kopf + [f"charuco_{int(cid)}", "ecke", "", c[0], c[1], "", "", "", "", "", "eigen"])
                    nmerk += 1
            cx, cy = m["centerOnBoardMm"]
            pos.append(kopf + ["brettmitte", "brettmitte", "", "", "", cx, cy, "",
                               m["scalePxPerMm"], m["rotationDeg"], "pi"])
        print(f"  {name}: {len(gut)} Bilder, {nmerk} Charuco-Ecken")
    return pix, pos


def schreiben(pfad, kopf, zeilen):
    with open(pfad, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(kopf)
        w.writerows(zeilen)
    print(f"{pfad}: {len(zeilen)} Zeilen")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--daten", default="~/ADP/messdaten")
    p.add_argument("--kalibrierung-decke",
                   default="/home/meric/ADP/ADP_flexible_Roboterzelle/data/calibration/cam_ceiling.json")
    p.add_argument("--out", default=str(HIER / "csv"))
    a = p.parse_args()
    daten = Path(a.daten).expanduser()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    p1, q1 = decke_zeilen(daten, a.kalibrierung_decke)
    p2, q2 = hand_zeilen(daten)
    schreiben(out / "rauschen_pixel.csv",
              ["layer", "kamera", "serie", "gruppe", "n_bilder", "grau_von", "grau_bis", "n_pixel",
               "sigma_rms", "sigma_median", "sigma_p95", "n_gesaettigt"], p1 + p2)
    schreiben(out / "rauschen_position.csv",
              ["layer", "kamera", "serie", "gruppe", "bild", "merkmal", "art", "groesse_mm", "u_px", "v_px",
               "x_mm", "y_mm", "z_mm", "px_pro_mm", "rot_deg", "quelle"], q1 + q2)


if __name__ == "__main__":
    import os
    main()
    sys.stdout.flush()
    os._exit(0)
