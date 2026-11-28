"""Extrahiert die Daten zur Güte der Handkamera-Kalibrierung (Intrinsik und Extrinsik/Hand-Auge) in CSV-Dateien.

Aktive Kalibrierung überall: cam_flange@2026-11-10T10:41:51Z-offline (in jeder verwendeten JSON geprüft).
Tag-/Brett-Erkennung und Lageschätzung kommen aus dem Paket tagloc des Messstands
(Snapshot von Branch handauge-schachbrett-offline, Commit 3165885, siehe systemcode_3165885/README.md).

Intrinsik (Brett bewegt sich, Kamera steht), Bilder 2026-11-10_143616/02_rauschen:
  intrinsik_bilder.csv     je Bild: Abstand Kamera-Brettebene (r_001-040), Lage der Brettmitte entlang der Brettachse (r_041-087)
Extrinsik (Hand-Auge):
  extrinsik_hoehen.csv     je Bild r_001-040: z der Brettmitte in Roboterbasis (Roboterpose · Hand-Auge · Brettpose)
  drehtest_versuche.csv    je Versuch der Reihen 900/902/904: Blattmitte und Blattnormale in Roboterbasis (Abweichung vom Mittel)
Ergebnisdateien der Kalibrierung:
  kalibrierung_ergebnis.csv  Kennwerte aus ergebnis_calibration/ und ergebnis_handeye/ (cam_flange.json)
  kalibrierung_quellen.csv   Datei (relativ zu messdaten/), Bytes, sha256 aller gelesenen Rohdateien

Die Plot- und Tabellenskripte lesen nur diese CSVs.
"""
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
SESSION = "01_roboter_wiederholgenauigkeit/rohdaten/2026-11-10_143616/02_rauschen"
ERG_CAL = "04_handauge_kalibrierung/ergebnis_calibration/cam_flange.json"
ERG_HE = "04_handauge_kalibrierung/ergebnis_handeye/cam_flange.json"
REIHEN = "02_use_case_reihen/rwg_branch"
DREH_REIHEN = (900, 902, 904)

# Brett: gemessener Maßstab (Nutzer, Messschieber/Lineal), Markerverhältnis wie in der Kalibrierkonfiguration
BRETT_X_MM, BRETT_Y_MM = 274.8, 174.7
COLS, ROWS = 11, 7
MARKER_ZU_FELD = 0.0185 / 0.025
# Distanzstück-Profile (Messschieber, keine kalibrierten Endmaße)
H1, H2, H3 = 19.9, 39.8, 59.7
ANSCHLAG = -2.25  # Mutter-Lage liegt 2,25 mm vor der Anlagefläche der Distanzstücke

# Lagen: (Reihe, Lage-Name, Sollposition mm, erste Bildnummer, letzte Bildnummer)
LAGEN = [
    ("tiefe", "ohne", 0.0, 1, 10),
    ("tiefe", "19,9", H1, 11, 20),
    ("tiefe", "39,8", H2, 21, 30),
    ("tiefe", "59,7", H3, 31, 40),
    ("x", "59,7", H3, 41, 41),
    ("x", "39,8", H2, 42, 51),
    ("x", "19,9", H1, 52, 54),
    ("x", "Mutter", ANSCHLAG, 55, 64),
    ("y", "Mutter", ANSCHLAG, 65, 68),
    ("y", "19,9", H1, 69, 74),
    ("y", "39,8", H2, 75, 76),
    ("y", "59,7", H3, 77, 77),
    ("y", "Mutter", ANSCHLAG, 78, 87),
]
RAND_BILD = 77  # Einzelbild am Bildrand (50 statt 60 Ecken)
VERWORFEN_TIEFE = "ohne"  # Lauf 0, siehe README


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
    ap.add_argument("--daten", default=str(Path.home() / "ADP" / "messdaten"), help="Rohdatenpfad (messdaten/)")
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
    for reihe, lage, soll, i0, i1 in LAGEN:
        for i in range(i0, i1 + 1):
            name = f"{SESSION}/r_{i:03d}"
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
            bilder[i] = dict(reihe=reihe, lage=lage, soll=soll, T=T, rms=rms, n=n,
                             z_basis=(Tb @ np.append(mitte, 1.0))[2] * 1000)
    # Lage der Brettmitte entlang der Brettachse (x- bzw. y-Reihe): Achse = Mittel der Brettachse im Kamerarahmen
    achsen = {}
    for r, spalte in (("x", 0), ("y", 1)):
        v = np.mean([b["T"][:3, spalte] for b in bilder.values() if b["reihe"] == r], axis=0)
        achsen[r] = v / np.linalg.norm(v)
    zeilen = []
    for i, b in sorted(bilder.items()):
        T = b["T"]
        abstand = abs(T[:3, 2] @ T[:3, 3]) * 1000
        neigung = np.degrees(np.arccos(abs(T[2, 2])))
        pos = ""
        if b["reihe"] in achsen:
            pos = f6((T @ np.append(mitte, 1.0))[:3] @ achsen[b["reihe"]] * 1000)
        zeilen.append([f"r_{i:03d}", b["reihe"], b["lage"], b["soll"], b["n"], f6(abstand), pos, f"{neigung:.3f}",
                       f"{b['rms']:.3f}", int(i == RAND_BILD), int(b["reihe"] == "tiefe" and b["lage"] == VERWORFEN_TIEFE)])
    schreiben("intrinsik_bilder.csv",
              ["bild", "reihe", "lage", "soll_mm", "n_ecken", "abstand_mm", "position_mm", "neigung_deg", "reproj_px",
               "randbild", "verworfen"], zeilen)

    # --- Extrinsik: absolute Höhe der Brettmitte in Roboterbasis (r_001-040)
    schreiben("extrinsik_hoehen.csv", ["bild", "lage", "soll_mm", "z_basis_mm", "verworfen"],
              [[f"r_{i:03d}", b["lage"], b["soll"], f6(b["z_basis"]), int(b["lage"] == VERWORFEN_TIEFE)]
               for i, b in sorted(bilder.items()) if b["reihe"] == "tiefe"])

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
