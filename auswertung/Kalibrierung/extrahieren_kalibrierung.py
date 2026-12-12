"""Extrahiert die Daten zur Güte der Handkamera-Kalibrierung (Intrinsik und Extrinsik/Hand-Auge) in CSV-Dateien.

Aktive Kalibrierung überall: cam_flange@2026-11-10T10:41:51Z-offline (in jeder verwendeten JSON geprüft).
Tag-/Brett-Erkennung und Lageschätzung kommen aus dem Paket tagloc des Messstands
(Snapshot von Branch handauge-schachbrett-offline, Commit 3165885, siehe systemcode_3165885/README.md).

Intrinsik (Brett bewegt sich, Kamera steht): Tiefe aus 2026-11-10_143616/02_rauschen, seitlich x aus
2026-12-04_102510/02_rauschen, seitlich y aus 2026-12-04_113728/02_rauschen:
Distanzstück-Test (Intrinsik = Tiefe und seitlich, Extrinsik = Höhe in Roboterbasis):
  distanzstuecke.csv       genau die Werte von distanzstuecke.pdf: je Panel/Serie/Lage Soll, gemessen, Abweichung, Bildnummern,
                           Drehung des Bretts, Kennung im Maßstab, Session; Panel "anschlag" = Rückkehr an den Anschlag
Extrinsik (Hand-Auge):
  drehtest_versuche.csv    je Versuch der Reihen 900/902/904: Blattmitte und Blattnormale in Roboterbasis (Abweichung vom Mittel)
Ergebnisdateien der Kalibrierung:
  kalibrierung_ergebnis.csv  Kennwerte aus ergebnis_calibration/ und ergebnis_handeye/ (cam_flange.json), Kamera relativ zum Flansch
                             (aus poseFlangeCam berechnet) und CAD-Sollwerte der Kamerahalterung
  kalibrierung_quellen.csv   Datei (relativ zu messdaten/), Bytes, sha256 aller gelesenen Rohdateien

Die Plot- und Tabellenskripte lesen nur diese CSVs.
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
CSV = HIER / "csv"
KALIB_ID = "cam_flange@2026-11-10T10:41:51Z-offline"
RW = "01_roboter_wiederholgenauigkeit/rohdaten"
SESSION = f"{RW}/2026-11-10_143616/02_rauschen"  # Tiefe (und frühere Seitenreihen, nicht mehr ausgewertet)
SESSION_X = f"{RW}/2026-12-04_102510/02_rauschen"  # seitlich x, 04.12.2026
SESSION_Y = f"{RW}/2026-12-04_113728/02_rauschen"  # seitlich y, 04.12.2026 (Wiederholung, Brett ganz im Bild)
ERG_CAL = "04_handauge_kalibrierung/ergebnis_calibration/cam_flange.json"
ERG_HE = "04_handauge_kalibrierung/ergebnis_handeye/cam_flange.json"
REIHEN = "02_use_case_reihen/rwg_branch"
DREH_REIHEN = (900, 902, 904)

# Brett: gemessener Maßstab (Nutzer, Messschieber/Lineal), Markerverhältnis wie in der Kalibrierkonfiguration
BRETT_X_MM, BRETT_Y_MM = 274.8, 174.7
COLS, ROWS = 11, 7
MARKER_ZU_FELD = 0.0185 / 0.025
# Distanzstück-Profile (Messschieber, keine kalibrierten Endmaße)
H1, H2, H3, H4 = 19.9, 39.8, 59.7, 79.6

# Lagen: (Session, Reihe, Lage-Name, Sollposition mm, erste Bildnummer, letzte Bildnummer).
# Seitlich: Anschlag ohne Sollwert (Lage am Anschlag nicht nachgemessen), Bezug ist die Lage 19,9 mm.
# Zuordnung der Distanzstücke laut Nutzer (04.12.2026); y: r_051-060 = 39,8 wiederholt.
LAGEN = [
    (SESSION, "tiefe", "ohne", 0.0, 1, 10),
    (SESSION, "tiefe", "19,9", H1, 11, 20),
    (SESSION, "tiefe", "39,8", H2, 21, 30),
    (SESSION, "tiefe", "59,7", H3, 31, 40),
    (SESSION_X, "x", "Anschlag", None, 1, 10),
    (SESSION_X, "x", "19,9", H1, 11, 20),
    (SESSION_X, "x", "39,8", H2, 21, 30),
    (SESSION_X, "x", "59,7", H3, 31, 40),
    (SESSION_X, "x", "79,6", H4, 41, 50),
    (SESSION_X, "x", "Anschlag", None, 51, 60),
    (SESSION_Y, "y", "Anschlag", None, 1, 10),
    (SESSION_Y, "y", "19,9", H1, 11, 20),
    (SESSION_Y, "y", "39,8", H2, 21, 30),
    (SESSION_Y, "y", "59,7", H3, 31, 40),
    (SESSION_Y, "y", "79,6", H4, 41, 50),
    (SESSION_Y, "y", "39,8", H2, 51, 60),
    (SESSION_Y, "y", "Anschlag", None, 61, 70),
]
# Lage nicht im Maßstab: Brett in x bei 79,6 mm um 0,7 Grad gegen die übrigen Lagen verdreht (Kontakt nur über eine Ecke
# möglich); Wert bleibt in CSV und Abbildung, nur markiert.
NICHT_IM_MASSSTAB = {("x", "79,6")}
VERWORFEN_TIEFE = "ohne"  # Lauf 0, siehe README

# CAD-Sollposition der Kamera (RGB-Optikzentrum) im Flanschrahmen in mm.
# Quellen: Franka "RealSenseD435 Camera Mount" (STEP) / Handbuch R02241 v1.1: Kameramitte 50 mm radial von der Flanschachse,
# Rückseite 40 mm unter der Oberseite der Halterung; Intel D415 Datenblatt Rev. 023: RGB 35 mm von der Gehäusemitte,
# Tiefenursprung 1,1 mm hinter dem Glas; D415-Werksextrinsik: RGB 0,2 mm hinter dem Tiefenursprung (also 1,3 mm hinter dem Glas)
# -> Tiefe 40 + 20 - 1,3 = 58,65 mm. Offen: Lage der Flanschebene relativ zur Oberseite der Halterung ist nicht bemaßt.
CAD_MM = (-50.0, -35.0, 58.65)


def sha256(pfad):
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def schreiben(name, kopf, zeilen):
    CSV.mkdir(exist_ok=True)
    with open(CSV / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(kopf)
        w.writerows(zeilen)
    print(f"geschrieben: csv/{name} ({len(zeilen)} Zeilen)")


def f6(x):
    return f"{x:.6f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--daten", default=os.path.expanduser(os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten")), help="Rohdatenpfad (messdaten/)")
    ap.add_argument("--adp-src", default=str(HIER / "systemcode_3165885" / "src"))
    a = ap.parse_args()
    D = Path(a.daten)
    sys.path.insert(0, a.adp_src)
    from tagloc import lens
    from tagloc.boards import BoardSpec, detect_board, matched_board_points
    from tagloc.calibration import load_calibration
    from tagloc.geometry import compose, from_position_quaternion, from_rvec_tvec
    from use_case_eval import target

    quellen = []

    def lesen(rel):
        quellen.append(rel)
        return D / rel

    # --- Ergebnisdateien der aktiven Kalibrierung
    cal = load_calibration(lesen(ERG_CAL))
    assert cal.calibration_id == KALIB_ID
    cal_j = json.load(open(D / ERG_CAL))
    he_j = json.load(open(lesen(ERG_HE)))
    assert he_j["calibrationId"] == KALIB_ID and cal_j["calibrationId"] == KALIB_ID
    schreiben("kalibrierung_ergebnis.csv", ["gruppe", "groesse", "wert"], [
        ["intrinsik", "rms_reprojektion_px", cal_j["rmsReprojectionError"]],
        ["intrinsik", "anzahl_aufnahmen", cal_j["sampleCount"]],
        ["intrinsik", "fx_px", cal_j["cameraMatrix"][0][0]],
        ["intrinsik", "fy_px", cal_j["cameraMatrix"][1][1]],
        ["hand_auge", "rms_position_mm", he_j["rmsPositionM"] * 1000],
        ["hand_auge", "rms_rotation_deg", he_j["rmsRotationDeg"]],
        ["hand_auge", "max_position_mm", he_j["maxPositionM"] * 1000],
        ["hand_auge", "max_rotation_deg", he_j["maxRotationDeg"]],
        ["hand_auge", "reprojektion_verfeinert_px", he_j["refinedReprojectionRmsPx"]],
        ["hand_auge", "anzahl_aufnahmen", he_j["sampleCount"]],
        *[["kamera_im_flansch_mm", ax, he_j["poseFlangeCam"]["position"][k] * 1000] for k, ax in enumerate("xyz")],
        *[["cad_soll_mm", ax, CAD_MM[k]] for k, ax in enumerate("xyz")],
    ])
    K = np.asarray(cal.camera_matrix, float)

    # --- Brett (gemessener Maßstab; y über eigenen Faktor)
    sq = BRETT_X_MM / COLS / 1000
    sy = (BRETT_Y_MM / ROWS) / (BRETT_X_MM / COLS)
    spec = BoardSpec("charuco", COLS, ROWS, sq, sq * MARKER_ZU_FELD, "DICT_5X5_100")
    mitte = np.array([COLS * sq / 2, ROWS * sq * sy / 2, 0.0])

    def brettpose(gray):
        """T_cam_board nach tagloc.boards.estimate_board_pose (IPPE + LM), mit getrenntem y-Maßstab."""
        s = detect_board(gray, spec)
        op, ip = matched_board_points(s, spec)
        op = op.copy()
        op[:, 1] *= sy
        im = lens.undistort_points(ip, cal).reshape(-1, 1, 2)
        z0 = np.zeros(5)
        _, rv, tv, _ = cv2.solvePnPGeneric(op, im, K, z0, flags=cv2.SOLVEPNP_IPPE)
        beste = None
        for r, t in zip(rv, tv):
            r, t = cv2.solvePnPRefineLM(op, im, K, z0, np.array(r, float), np.array(t, float))
            p, _ = cv2.projectPoints(op, r, t, K, z0)
            e = float(np.sqrt(np.mean(np.sum((p.reshape(-1, 2) - im.reshape(-1, 2)) ** 2, 1))))
            if beste is None or e < beste[0]:
                beste = (e, r, t)
        return from_rvec_tvec(beste[1], beste[2]), beste[0], len(ip)

    # --- Intrinsik: Bilder je Lage
    bilder = {}
    for sess, reihe, lage, soll, i0, i1 in LAGEN:
        for i in range(i0, i1 + 1):
            name = f"{sess}/r_{i:03d}"
            png = lesen(name + ".png")
            j = json.load(open(lesen(name + ".json")))
            assert j["pi"]["calibration"]["content"]["calibrationId"] == KALIB_ID, name
            assert j["pi"]["intrinsics"]["calibrationId"] == KALIB_ID, name
            T, rms, n = brettpose(cv2.imread(str(png), cv2.IMREAD_GRAYSCALE))
            he = j["pi"]["hand_eye"]["content"]
            assert he["calibrationId"] == KALIB_ID
            assert np.allclose(he["poseFlangeCam"]["position"], he_j["poseFlangeCam"]["position"])
            X = from_position_quaternion(he["poseFlangeCam"]["position"], he["poseFlangeCam"]["orientation"])
            F = j["client"]["actual"]["flangeInBase"]
            Tb = compose(from_position_quaternion(F["position"], F["orientation"]), X, T)
            bilder[(sess, i)] = dict(i=i, sess=sess, reihe=reihe, lage=lage, soll=soll, T=T, rms=rms, n=n,
                             z_basis=(Tb @ np.append(mitte, 1.0))[2] * 1000)
    # --- Distanzstück-Test: genau die geplotteten Werte (Lage 'ohne' = Lauf 0 verworfen, nicht enthalten)
    def bildnr(ids):
        return f"r_{min(ids):03d}-r_{max(ids):03d}"

    def kurz(sess):
        return sess.split("/")[-2]

    zeilen = []
    # (a) Tiefe: Abstand Kamera-Brettebene relativ zur Lage 19,9 (Abnahme des Abstands = Zunahme der Lage)
    tl = {}
    for _, b in sorted(bilder.items()):
        if b["reihe"] == "tiefe" and b["lage"] != VERWORFEN_TIEFE:
            tl.setdefault(b["lage"], dict(soll=b["soll"], ids=[], v=[]))
            tl[b["lage"]]["ids"].append(b["i"])
            tl[b["lage"]]["v"].append(abs(b["T"][:3, 2] @ b["T"][:3, 3]) * 1000)
    ref = np.mean(tl["19,9"]["v"])
    for l, e in tl.items():
        soll = e["soll"] - H1
        gem = ref - np.mean(e["v"])
        zeilen.append(["tiefe", "tiefe", e["soll"], f6(soll), f6(gem), f6(gem - soll), len(e["ids"]), bildnr(e["ids"]),
                       int(l == "19,9"), "", 1, kurz(SESSION)])
    # (b) seitlich: Lage der Brettmitte entlang der Brettachse der Reihe (x: Brett-x, y: Brett-y; Mittel im Kamerarahmen),
    # Lagenmittel, relativ zur Lage 19,9 mm. Drehung = Drehwinkel des Bretts um die Kameraachse relativ zur ersten Lage (Anschlag).
    for r, spalte in (("x", 0), ("y", 1)):
        bb = [b for _, b in sorted(bilder.items()) if b["reihe"] == r]
        v = np.mean([b["T"][:3, spalte] for b in bb], axis=0)
        achse = v / np.linalg.norm(v)
        gruppen = []
        for b in bb:
            if not gruppen or gruppen[-1]["lage"] != b["lage"]:
                gruppen.append(dict(lage=b["lage"], soll=b["soll"], ids=[], p=[], w=[]))
            gruppen[-1]["ids"].append(b["i"])
            gruppen[-1]["p"].append((b["T"] @ np.append(mitte, 1.0))[:3] @ achse * 1000)
            gruppen[-1]["w"].append(np.degrees(np.arctan2(b["T"][1, 0], b["T"][0, 0])))
        for g in gruppen:
            g["pos"], g["dreh"] = float(np.mean(g["p"])), float(np.mean(g["w"]))
        dist = [g for g in gruppen if g["soll"] is not None]
        vz = np.sign(np.polyfit([g["soll"] for g in dist], [g["pos"] for g in dist], 1)[0])
        g_ref = next(g for g in dist if g["lage"] == "19,9")
        w0 = gruppen[0]["dreh"]
        for g in dist:
            sr = g["soll"] - H1
            gem = vz * (g["pos"] - g_ref["pos"])
            zeilen.append(["seitlich", r, g["soll"], f6(sr), f6(gem), f6(gem - sr), len(g["ids"]), bildnr(g["ids"]),
                           int(g is g_ref), f6(g["dreh"] - w0), int((r, g["lage"]) not in NICHT_IM_MASSSTAB), kurz(bb[0]["sess"])])
        an = [g for g in gruppen if g["soll"] is None]
        if len(an) >= 2:  # Rückkehr an den Anschlag: Abstand der letzten zur ersten Anschlag-Lage
            d_an = vz * (an[-1]["pos"] - an[0]["pos"])
            zeilen.append(["anschlag", r, "", f6(0.0), f6(d_an), f6(d_an), len(an[0]["ids"]) + len(an[-1]["ids"]),
                           bildnr(an[0]["ids"]) + "," + bildnr(an[-1]["ids"]), 0, f6(an[-1]["dreh"] - w0), 0, kurz(bb[0]["sess"])])
    # (c) Höhe der Distanzstücke in Roboterbasis (absolut): z der Brettmitte
    for l in ("19,9", "39,8", "59,7"):
        bl = [b for b in bilder.values() if b["reihe"] == "tiefe" and b["lage"] == l]
        sl = bl[0]["soll"]
        zs = [b["z_basis"] for b in bl]
        zeilen.append(["hoehe", "z", sl, f6(sl), f6(np.mean(zs)), f6(np.mean(zs) - sl), len(bl), bildnr([b["i"] for b in bl]),
                       0, "", 0, kurz(SESSION)])
    schreiben("distanzstuecke.csv",
              ["panel", "serie", "lage_soll_mm", "soll_mm", "gemessen_mm", "abweichung_mm", "n_bilder", "bilder", "bezug",
               "drehung_rel_grad", "im_massstab", "session"], zeilen)

    # --- Extrinsik: Drehtest (Blattpose aus den Roh-Ecken der Blattmarker 0-3, wie use_case_eval.measure)
    zeilen = []
    for reihe in DREH_REIHEN:
        for v in range(1, 13):
            rel = f"{REIHEN}/reihe_{reihe}/versuch_{v:03d}.json"
            d = json.load(open(lesen(rel)))
            c = d["client"]
            assert c["schema"] == "wsc.optical-axis-test/1"
            he = d["pi"]["hand_eye"]["content"]
            assert c["calibrationId"] == KALIB_ID == he["calibrationId"] == d["pi"]["calibration"]["content"]["calibrationId"]
            assert np.allclose(he["poseFlangeCam"]["position"], he_j["poseFlangeCam"]["position"])
            assert np.allclose(d["pi"]["calibration"]["content"]["cameraMatrix"], cal_j["cameraMatrix"])
            X = from_position_quaternion(he["poseFlangeCam"]["position"], he["poseFlangeCam"]["orientation"])
            F = from_position_quaternion(c["reachedFlangeInBase"]["position"], c["reachedFlangeInBase"]["orientation"])
            mk = d["messung"]["zwischenwerte"]["marker"]
            ids = sorted(int(k) for k in mk)
            assert ids == [0, 1, 2, 3]
            op = np.vstack([target.sheet_marker_corners(i) for i in ids])
            ip = np.vstack([lens.undistort_points(np.array(mk[str(i)]["eckenRohPx"], float), cal) for i in ids])
            _, rv, tv = cv2.solvePnP(op, ip, K, None, flags=cv2.SOLVEPNP_IPPE)
            rv, tv = cv2.solvePnPRefineLM(op, ip, K, None, rv, tv)
            Tcs = from_rvec_tvec(rv, tv / 1000.0)  # Blatt in Kamera, Meter (Blattgeometrie in mm)
            Tb = compose(F, X, Tcs)
            Tb[:3, 3] *= 1000.0  # ab hier mm
            Tcs[:3, 3] *= 1000.0
            ref = from_position_quaternion(c["referenceCameraInBase"]["position"], c["referenceCameraInBase"]["orientation"])
            zeilen.append([reihe, v, c["angleDeg"], f6(Tb[0, 3]), f6(Tb[1, 3]), f6(Tb[2, 3]),
                           f6(Tb[0, 2]), f6(Tb[1, 2]), f6(Tb[2, 2]),
                           *[f6(x) for x in ref[:3, 0]], *[f6(x) for x in ref[:3, 1]], *[f6(x) for x in ref[:3, 2]],
                           f6(Tcs[2, 3]), f6(abs(Tcs[:3, 2] @ Tcs[:3, 3]))])
    schreiben("drehtest_versuche.csv",
              ["reihe", "versuch", "winkel_deg", "blattmitte_x_mm", "blattmitte_y_mm", "blattmitte_z_mm",
               "normale_x", "normale_y", "normale_z", "ref_ux", "ref_uy", "ref_uz", "ref_vx", "ref_vy", "ref_vz",
               "ref_wx", "ref_wy", "ref_wz", "abstand_z_mm", "hoehe_mm"], zeilen)

    q = [[rel, (D / rel).stat().st_size, sha256(D / rel)] for rel in sorted(set(quellen))]
    schreiben("kalibrierung_quellen.csv", ["datei", "bytes", "sha256"], q)


if __name__ == "__main__":
    main()
