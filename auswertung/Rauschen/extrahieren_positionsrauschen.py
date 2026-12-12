"""Extrahiert Kamerapose, Modulposition und Tagpose je Einzelbild in drei CSV-Dateien (Langformat).

Detektor, Pose, Kamera- und Modullokalisierung kommen aus dem Paket tagloc des Messstands
(--adp-src, Snapshot von Branch handauge-schachbrett-offline, Commit 3165885).

  kamerapose_layer1.csv    Layer 1: Kamerapose je Bild, gemeinsam (Joint-PnP, wie der Job) und je einzelnem Welt-Tag
  modulposition_layer1.csv Layer 1: Modul-Tags 1, 3 je Bild, Verfahren voll3d und strahl_hoehe (wie das Frontend)
  tagpose_layer2.csv       Layer 2: Tagpose im Kamerarahmen, lauf_003 (Tag 2) und lauf_005-008 (Welt-Tags; lauf_004 ausgeschlossen)

Das Plotskript plot_positionsrauschen.py liest nur diese CSVs.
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
SERIE_DECKE = "LV1_Messrauschen/lauf_001"
# lauf_004 (Tag 583, Wiederholung) ist auf Nutzerentscheid ausgeschlossen
SERIEN_HAND = [f"LV2_Messrauschen/lauf_{i:03d}" for i in (3, 5, 6, 7, 8)]
MODUL_TAGS = (1, 3)
WELT_TAGS = (583, 584, 585, 586)
KALIB_HAND_ID = "cam_flange@2026-11-10T10:41:51Z-offline"
# Katalog-Hoehe des Tags ueber dem Boden (Frontend: floorZ - bounds.min[2] + tag.position[2]),
# Modulkatalog Revision 38 (backend/catalog/module_catalog.json, 27.11.2026):
#   Tag 1 (ROBOT_FRANKA): 0 + 1,00099 - 0,01241 ; Tag 3 (MOD-8): 0 + 0,06400 + 0,71680
KATALOG_HOEHE_M = {1: 1.0009850120544435 - 0.012411350426692743, 3: 0.06399999856948853 + 0.7168}


def system_importieren(adp_src):
    sys.path.insert(0, str(Path(adp_src).expanduser()))
    global build_detector, estimate_tag_poses, load_calibration, load_tag_map
    global localize_camera, locate_modules, compose, invert, point_on_ray_at_height
    from tagloc.calibration import load_calibration
    from tagloc.detector import build_detector
    from tagloc.geometry import compose, invert, point_on_ray_at_height
    from tagloc.localize import localize_camera, locate_modules
    from tagloc.pose import estimate_tag_poses
    from tagloc.tagmap import load_tag_map


def quaternion(R):
    """Einheitsquaternion (w, x, y, z) einer Rotationsmatrix, Vorzeichen w >= 0."""
    q = np.empty(4)
    r = np.asarray(R, dtype=np.float64)
    q[0] = np.sqrt(max(0.0, 1 + r[0, 0] + r[1, 1] + r[2, 2])) / 2
    q[1] = np.sqrt(max(0.0, 1 + r[0, 0] - r[1, 1] - r[2, 2])) / 2
    q[2] = np.sqrt(max(0.0, 1 - r[0, 0] + r[1, 1] - r[2, 2])) / 2
    q[3] = np.sqrt(max(0.0, 1 - r[0, 0] - r[1, 1] + r[2, 2])) / 2
    q[1] = np.copysign(q[1], r[2, 1] - r[1, 2])
    q[2] = np.copysign(q[2], r[0, 2] - r[2, 0])
    q[3] = np.copysign(q[3], r[1, 0] - r[0, 1])
    if q[0] < 0:
        q = -q
    return q / np.linalg.norm(q)


def fmt(v, n=6):
    return "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.{n}f}"


def pose_spalten(T_mm, R):
    """x, y, z in mm und Quaternion (w, x, y, z) einer Pose."""
    q = quaternion(R)
    return [fmt(T_mm[0]), fmt(T_mm[1]), fmt(T_mm[2])] + [fmt(c, 9) for c in q]


def bilder_decke(daten):
    ordner = Path(daten) / "03_messkette" / "LV1_Messrauschen" / "lauf_001"
    bilder = sorted(ordner.glob("*.png"))
    if not bilder:
        sys.exit(f"keine Bilder in {ordner}")
    return bilder


ECKEN = ("pixel", "subpix")  # pixel = Betriebszustand (cam_ceiling), subpix = Vergleich mit Subpixel-Ecken


def auswerten_decke(daten, kalib_pfad, tagmap_pfad, ecken="pixel"):
    kal = load_calibration(Path(kalib_pfad))
    tag_map = load_tag_map(Path(tagmap_pfad))
    bilder = bilder_decke(daten)
    print(f"Layer 1 ({ecken}): {len(bilder)} Bilder, Kalibrierung {kal.calibration_id if hasattr(kal, 'calibration_id') else ''}")
    # Voreinstellung cam_ceiling im Messstand (Snapshot server.py): KEINE Subpixel-Ecken, nur Abtastraster 8
    # Vergleich "subpix": dieselbe Voreinstellung PLUS Subpixel-Ecken
    if ecken == "subpix":
        det = build_detector("tag36h11", "aruco", subpixel_corner_refinement=True, corner_refinement_method="subpix",
                             detector_parameters={"perspectiveRemovePixelPerCell": 8})
    else:
        det = build_detector("tag36h11", "aruco", subpixel_corner_refinement=False,
                             detector_parameters={"perspectiveRemovePixelPerCell": 8})
    referenzen = tag_map.reference_poses()
    kam, mod, zaehler = [], [], {}
    for i, pfad in enumerate(bilder, 1):
        g = cv2.imread(str(pfad), cv2.IMREAD_GRAYSCALE)
        if i == 1 and tuple(kal.image_size) != (g.shape[1], g.shape[0]):
            sys.exit(f"Kalibrierung imageSize {kal.image_size} passt nicht zu Bild {g.shape[::-1]}")
        # genau wie job.py: Tag-Groesse aus der Karte, Rueckfall 0,08 m, Reprojektionsgrenze 3 px
        tag_poses = estimate_tag_poses(det.detect(g), kal, tag_map=tag_map, default_size_m=0.08,
                                       max_reprojection_error_px=3.0)
        for tp in tag_poses:
            zaehler[tp.tag_id] = zaehler.get(tp.tag_id, 0) + 1
        loc = localize_camera(tag_poses, tag_map, max_reprojection_error_px=3.0, calibration=kal)
        if loc is None:
            print(f"  Bild {i}: keine Kamerapose")
            continue
        welt = [t for t in tag_poses if t.tag_id in referenzen]
        # gemeinsame Loesung wie im Job
        T = loc.pose_world_cam
        kam.append([SERIE_DECKE, ecken, i, "gemeinsam", "", loc.solver, len(loc.world_tag_ids),
                    fmt(loc.reprojection_error_px)] + pose_spalten(T[:3, 3] * 1000, T[:3, :3]))
        # je Welt-Tag allein: T_world_cam = T_world_tag * T_cam_tag^-1
        for t in welt:
            Tc = compose(referenzen[t.tag_id], invert(t.pose_cam_tag))
            kam.append([SERIE_DECKE, ecken, i, f"einzeln_{t.tag_id}", t.tag_id, "single", 1,
                        fmt(t.reprojection_error_px)] + pose_spalten(Tc[:3, 3] * 1000, Tc[:3, :3]))
        # Module wie job.py (locate_modules) und Strahl-Hoehe wie das Frontend (pointOnRayAtHeight)
        orte = locate_modules(tag_poses, tag_map, localization=loc, frame_id="world")
        cam = T[:3, 3]
        for o in orte:
            if o.tag_id not in MODUL_TAGS:
                continue
            P = o.pose
            yaw = np.degrees(np.arctan2(P[1, 0], P[0, 0]))
            mod.append([SERIE_DECKE, ecken, i, o.tag_id, "voll3d", fmt(P[0, 3] * 1000), fmt(P[1, 3] * 1000),
                        fmt(P[2, 3] * 1000), fmt(yaw), fmt(o.reprojection_error_px), len(loc.world_tag_ids),
                        fmt(KATALOG_HOEHE_M[o.tag_id] * 1000)])
            hit = point_on_ray_at_height(cam, P[:3, 3], KATALOG_HOEHE_M[o.tag_id])
            if hit is None:  # Frontend: Rueckfall auf die gemessene Position
                hit = tuple(P[:3, 3])
            mod.append([SERIE_DECKE, ecken, i, o.tag_id, "strahl_hoehe", fmt(hit[0] * 1000), fmt(hit[1] * 1000),
                        fmt(hit[2] * 1000), fmt(yaw), fmt(o.reprojection_error_px), len(loc.world_tag_ids),
                        fmt(KATALOG_HOEHE_M[o.tag_id] * 1000)])
    print("  Tags (Bilder mit Pose je Tag):", dict(sorted(zaehler.items())))
    return kam, mod


def kalibrierung_hand(daten):
    """Kalibrierung aus den JSONs von lauf_003, alle identisch (assert)."""
    ordner = Path(daten) / "03_messkette" / "LV2_Messrauschen" / "lauf_003"
    docs = {}
    for jp in sorted(ordner.glob("r_*.json")):
        k = json.loads(jp.read_text())["pi"]["calibration"]["content"]
        docs[json.dumps(k, sort_keys=True)] = k
    assert len(docs) == 1, f"{len(docs)} verschiedene Kalibrierungen in lauf_003"
    doc = next(iter(docs.values()))
    assert doc["calibrationId"] == KALIB_HAND_ID, doc["calibrationId"]
    with tempfile.TemporaryDirectory() as tmp:
        pfad = Path(tmp) / "cam_flange.json"
        pfad.write_text(json.dumps(doc))
        return load_calibration(pfad)


def auswerten_hand(daten, tagmap_pfad):
    kal = kalibrierung_hand(daten)
    tag_map = load_tag_map(Path(tagmap_pfad))
    print(f"Layer 2: Kalibrierung {KALIB_HAND_ID} ({kal.model}) fuer lauf_003-008")
    # Voreinstellung cam_flange im Messstand: Subpixel-Ecken (subpix), keine detector_parameters
    det = build_detector("tag36h11", "aruco", subpixel_corner_refinement=True, corner_refinement_method="subpix")
    zeilen = []
    for serie in SERIEN_HAND:
        ordner = Path(daten) / "03_messkette" / serie.split("/")[0] / serie.split("/")[1]
        bilder = sorted(ordner.glob("*.png"))
        zaehler, n_bilder = {}, len(bilder)
        for i, pfad in enumerate(bilder, 1):
            g = cv2.imread(str(pfad), cv2.IMREAD_GRAYSCALE)
            if tuple(kal.image_size) != (g.shape[1], g.shape[0]):
                sys.exit(f"Kalibrierung imageSize {kal.image_size} passt nicht zu Bild {g.shape[::-1]}")
            # Tag 2 (lauf_003) steht nicht in der Karte: Rueckfall 0,08 m wie im System; keine Reprojektionsgrenze
            for tp in estimate_tag_poses(det.detect(g), kal, tag_map=tag_map, default_size_m=0.08):
                P = tp.pose_cam_tag
                s_mm = tag_map.size_for(tp.tag_id, 0.08) * 1000
                zeilen.append([serie, i, tp.tag_id, fmt(s_mm, 1), fmt(tp.reprojection_error_px),
                               fmt(tp.observation.side_length_px() / s_mm, 4)]
                              + pose_spalten(P[:3, 3] * 1000, P[:3, :3]))
                zaehler[tp.tag_id] = zaehler.get(tp.tag_id, 0) + 1
        print(f"  {serie}: {n_bilder} Bilder, Detektionen je Tag: {dict(sorted(zaehler.items()))}")
    return zeilen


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
    p.add_argument("--adp-src", default=str(HIER / "systemcode_3165885" / "src"),
                   help="src-Ordner des Messstand-Systems (Paket tagloc, Commit 3165885)")
    p.add_argument("--kalibrierung-decke", default=None, help="Standard: <adp-src>/../data/calibration/cam_ceiling.json")
    p.add_argument("--tagmap", default=None, help="Standard: <adp-src>/../config/tagmap.json")
    p.add_argument("--out", default=str(HIER / "csv"))
    a = p.parse_args()
    daten = Path(a.daten).expanduser()
    system_importieren(a.adp_src)
    wurzel = Path(a.adp_src).expanduser().parent
    kalib = a.kalibrierung_decke or wurzel / "data" / "calibration" / "cam_ceiling.json"
    tagmap = a.tagmap or wurzel / "config" / "tagmap.json"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    kam, mod = [], []
    for e in ECKEN:
        k, m = auswerten_decke(daten, kalib, tagmap, e)
        kam += k
        mod += m
    l2 = auswerten_hand(daten, tagmap)
    pose = ["x_mm", "y_mm", "z_mm", "q_w", "q_x", "q_y", "q_z"]
    schreiben(out / "kamerapose_layer1.csv",
              ["serie", "ecken", "bild", "verfahren", "tag_id", "loeser", "n_welttags", "reproj_px"] + pose, kam)
    schreiben(out / "modulposition_layer1.csv",
              ["serie", "ecken", "bild", "tag_id", "verfahren", "x_mm", "y_mm", "z_mm", "yaw_deg", "reproj_px",
               "n_welttags", "hoehe_h_mm"], mod)
    schreiben(out / "tagpose_layer2.csv",
              ["serie", "bild", "tag_id", "groesse_mm", "reproj_px", "px_pro_mm"] + pose, l2)

    quellen_schreiben(out / "positionsrauschen_quellen.csv", daten, ["03_messkette/LV1_Messrauschen/lauf_001/*.png", "03_messkette/LV2_Messrauschen/lauf_003/r_*.json", "03_messkette/LV2_Messrauschen/lauf_003/r_*.png", "03_messkette/LV2_Messrauschen/lauf_00[5-8]/*.png"])


if __name__ == "__main__":
    main()
