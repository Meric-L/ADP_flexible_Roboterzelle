"""Extrahiert den Kinematik-Test (Brett fest, Roboter in 5 Gelenkstellungen) in CSV-Dateien.

Rohdaten: 01_roboter_wiederholgenauigkeit/rohdaten/2026-11-26_120133_kinematik/02_rauschen (50 Bilder, 5 Stellungen x 10).
Aktive Kalibrierung in jeder JSON geprüft: cam_flange@2026-11-10T10:41:51Z-offline (Intrinsik und Hand-Auge).
Brett (ChArUco 11x7, gemessener Maßstab) und Lage wie in Kalibrierung/extrahieren_kalibrierung.py:
  tagloc (eingefrorene Kopie Kalibrierung/systemcode_3165885/src): detect_board, undistort_points, IPPE + LM,
  T_base_board = flangeInBase · poseFlangeCam · T_cam_board.

Ausgabe:
  csv/kinematik_bilder.csv   je Bild: Stellung, Gelenkwinkel (Grad), Ecken, Reprojektions-RMS, Brettmitte (mm) und Brettrotation in Roboterbasis
  csv/kinematik_stellungen.csv  je Stellung: Gelenkwinkel, Ecken, Mittelwerte, Streuung (µm), Abweichung zur Stellung 1 (mm, Grad),
                                größte Gelenkänderung (Grad); genau die Werte von kinematik.pdf und kinematik.tex
  csv/kinematik_quellen.csv  Datei (relativ zu messdaten/), Bytes, sha256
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
SESSION = "01_roboter_wiederholgenauigkeit/rohdaten/2026-11-26_120133_kinematik/02_rauschen"
BRETT_X_MM, BRETT_Y_MM = 274.8, 174.7
COLS, ROWS = 11, 7
MARKER_ZU_FELD = 0.0185 / 0.025
GRENZE_RAD = 0.05  # neue Stellung, wenn sich ein Gelenk gegenüber dem Vorbild um mehr ändert


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def schreiben(name, kopf, zeilen):
    CSV.mkdir(exist_ok=True)
    with open(CSV / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(kopf)
        w.writerows(zeilen)
    print(f"geschrieben: csv/{name} ({len(zeilen)} Zeilen)")


def f6(x):
    return f"{float(x):.6f}"


def mittel_rotation(Rs):
    U, _, Vt = np.linalg.svd(np.mean(Rs, axis=0))
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1
        R = U @ Vt
    return R


def winkel_deg(Ra, Rb):
    c = (np.trace(Ra.T @ Rb) - 1) / 2
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--daten", default=os.path.expanduser(os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten")), help="Rohdatenpfad (messdaten/)")
    ap.add_argument("--adp-src", default=str(HIER.parent / "Kalibrierung" / "systemcode_3165885" / "src"))
    a = ap.parse_args()
    D = Path(a.daten)
    sys.path.insert(0, a.adp_src)
    from tagloc import lens
    from tagloc.boards import BoardSpec, detect_board, matched_board_points
    from tagloc.calibration import load_calibration  # noqa: F401
    from tagloc.geometry import compose, from_position_quaternion, from_rvec_tvec

    sq = BRETT_X_MM / COLS / 1000
    sy = (BRETT_Y_MM / ROWS) / (BRETT_X_MM / COLS)
    spec = BoardSpec("charuco", COLS, ROWS, sq, sq * MARKER_ZU_FELD, "DICT_5X5_100")
    mitte = np.array([COLS * sq / 2, ROWS * sq * sy / 2, 0.0])

    quellen = []
    ordner = D / SESSION
    jsons = sorted(ordner.glob("r_*.json"))
    assert len(jsons) == 50
    bilder = []
    for jp in jsons:
        png = jp.with_suffix(".png")
        quellen += [jp.relative_to(D), png.relative_to(D)]
        j = json.load(open(jp))
        cal_j = j["pi"]["calibration"]["content"]
        he = j["pi"]["hand_eye"]["content"]
        assert cal_j["calibrationId"] == KALIB_ID == he["calibrationId"] == j["pi"]["intrinsics"]["calibrationId"]
        assert j["pi"]["image_shape"][:2] == [1080, 1920]
        K = np.asarray(cal_j["cameraMatrix"], float)

        cal = _cal_aus_json(cal_j)
        gray = cv2.imread(str(png), cv2.IMREAD_GRAYSCALE)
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
        T = from_rvec_tvec(beste[1], beste[2])
        X = from_position_quaternion(he["poseFlangeCam"]["position"], he["poseFlangeCam"]["orientation"])
        F = j["client"]["actual"]["flangeInBase"]
        Tb = compose(from_position_quaternion(F["position"], F["orientation"]), X, T)
        c = (Tb @ np.append(mitte, 1.0))[:3] * 1000
        bilder.append(dict(name=jp.stem, q=np.array(j["client"]["actual"]["joints"], float), n=len(ip), rms=beste[0],
                           c=c, R=Tb[:3, :3].copy()))

    # Stellungen: neue Stellung, sobald sich die Gelenke gegenüber dem Vorbild ändern
    nr = 0
    for i, b in enumerate(bilder):
        if i > 0 and np.abs(b["q"] - bilder[i - 1]["q"]).max() > GRENZE_RAD:
            nr += 1
        b["st"] = nr + 1
    assert sorted(set(b["st"] for b in bilder)) == [1, 2, 3, 4, 5]
    zeilen = []
    for b in bilder:
        zeilen.append([b["name"], b["st"], *[f6(np.degrees(x)) for x in b["q"]], b["n"], f6(b["rms"]),
                       *[f6(x) for x in b["c"]], *[f6(x) for x in b["R"].ravel()]])
    schreiben("kinematik_bilder.csv",
              ["bild", "stellung", *[f"q{k}_deg" for k in range(1, 8)], "ecken", "reproj_rms_px",
               "mitte_x_mm", "mitte_y_mm", "mitte_z_mm", *[f"R{r}{c}" for r in range(3) for c in range(3)]], zeilen)

    st = {}
    for k in range(1, 6):
        bs = [b for b in bilder if b["st"] == k]
        assert len(bs) == 10
        C = np.array([b["c"] for b in bs])
        st[k] = dict(q=np.degrees(np.mean([b["q"] for b in bs], axis=0)), n=bs[0]["n"], nmin=min(b["n"] for b in bs),
                     c=C.mean(0), R=mittel_rotation([b["R"] for b in bs]),
                     s=float(np.sqrt(np.mean(np.sum((C - C.mean(0)) ** 2, 1)))) * 1000)
    zeilen = []
    for k, e in st.items():
        d = e["c"] - st[1]["c"]
        zeilen.append([k, *[f6(x) for x in e["q"]], e["n"], e["nmin"], *[f6(x) for x in e["c"]], *[f6(x) for x in e["R"][:, 2]],
                       f6(e["s"]), *[f6(x) for x in d], f6(np.linalg.norm(d)), f6(winkel_deg(st[1]["R"], e["R"])),
                       f6(np.abs(e["q"] - st[1]["q"]).max())])
    schreiben("kinematik_stellungen.csv",
              ["stellung", *[f"q{k}_deg" for k in range(1, 8)], "ecken", "ecken_min", "mitte_x_mm", "mitte_y_mm", "mitte_z_mm",
               "normale_x", "normale_y", "normale_z", "streuung_um", "dx_mm", "dy_mm", "dz_mm", "d_mm", "rot_deg",
               "max_gelenk_deg"], zeilen)

    q = [[str(p), (D / p).stat().st_size, sha256(D / p)] for p in sorted(set(quellen))]
    schreiben("kinematik_quellen.csv", ["datei", "bytes", "sha256"], q)


def _cal_aus_json(cal_j):
    from tagloc.calibration import load_calibration
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "cam.json"
        p.write_text(json.dumps(cal_j))
        return load_calibration(p)


if __name__ == "__main__":
    main()
