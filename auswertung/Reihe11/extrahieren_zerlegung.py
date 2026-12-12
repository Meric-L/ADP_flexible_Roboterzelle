"""Zerlegung des Layer-2-Ablagefehlers e der Reihe 11 in Lokalisierung L und Ausfuehrung A (e = L + A), Blatt-KS, mm.

Ausgabe: csv/reihe11_zerlegung.csv (pose, versuch, ex, ey, Lx, Ly, Ax, Ay) und csv/reihe11_zerlegung_quellen.csv
(Pfad, Groesse, SHA-256 der verwendeten JSON und Kontrollfotos). Das Plotskript liest nur diese CSV.
Nur Layer 2 (table.precision == "precise"), messung.ok, Versuch 41 ausgeklammert.
C = Kamerazentrum ueber dem Blatt aus solvePnP (IPPE + LM) auf den Blattmarkern des Kontrollfotos (Systemcode use_case_eval/tagloc,
Kalibrierung aus der Versuchs-JSON). dcam = Ist- minus Soll-Kameraposition am Fotoschritt (Hand-Auge poseFlangeCam), ins Blatt-KS gedreht.
L = C - dcam, A = e - L. Siehe README.md.
"""
import os
import argparse
import csv
import hashlib
import json
import math
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HIER = Path(__file__).resolve().parent
SRC = HIER.parent / "Kalibrierung/systemcode_3165885/src"
sys.path.insert(0, str(SRC))
from use_case_eval import measure as M, target as T  # noqa: E402
from tagloc.calibration import load_calibration  # noqa: E402
from tagloc.lens import undistort_points  # noqa: E402

REIHE = "02_use_case_reihen/main_use-case/reihe_011"
ORDNER = {"r10_pose1_neu": "1", "r10_pose1_180grad": "2", "pose1": "3", "pose2": "4", "pose3": "5", "pose4": "6", "pose5": "7"}
AUSGEKLAMMERT = {41}
POSE_3B = {9, 10}  # Dateinummern (Tisch angestossen, siehe README)


def quat_to_R(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def yaw(q):
    x, y, z, w = q
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def T_of(p):
    t = np.eye(4)
    t[:3, :3] = quat_to_R(p["orientation"])
    t[:3, 3] = p["position"]
    return t


def kamerazentrum(d, png):
    """Kamerazentrum (x, y) in mm im Blatt-KS aus dem Kontrollfoto."""
    tmp = Path(tempfile.mkdtemp()) / "c.json"
    tmp.write_text(json.dumps(d["pi"]["calibration"]["content"]))
    cal = load_calibration(tmp)
    gray = M._gray(cv2.imread(str(png)))
    found = M._detect(gray)
    blurred = gray.astype(np.float32)

    def und(raw):
        r = M._refine_quad(blurred, raw, cal)
        return r if r is not None else undistort_points(raw, cal)

    ids = sorted(i for i in found if i in T.SHEET_MARKERS)
    obj = np.vstack([T.sheet_marker_corners(i) for i in ids])
    px = np.vstack([und(found[i]) for i in ids])
    K = np.asarray(cal.camera_matrix, float)
    _, rv, tv = cv2.solvePnP(obj, px, K, None, flags=cv2.SOLVEPNP_IPPE)
    rv, tv = cv2.solvePnPRefineLM(obj, px, K, None, rv, tv)
    R, _ = cv2.Rodrigues(rv)
    return (-R.T @ tv.reshape(3))[:2]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--daten", default=os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten"), help="Wurzel der Messdaten")
    wurzel = Path(ap.parse_args().daten).expanduser()
    zeilen, quellen = [], []
    for pfad in sorted((wurzel / REIHE).glob("*/versuch_*.json")):
        roh = pfad.read_bytes()
        d = json.loads(roh)
        c = d["client"]
        n = int(pfad.stem.split("_")[1])
        if c["table"]["precision"] != "precise" or n in AUSGEKLAMMERT or not d["messung"].get("ok"):
            continue
        pose = next(v for k, v in ORDNER.items() if pfad.parent.name.startswith(k))
        if pose == "3":
            pose = "3b" if n in POSE_3B else "3a"
        png = pfad.with_suffix(".png")
        X = T_of(c["poseFlangeCam"])
        photo = next(s for s in c["route"] if s.get("role") == "photo")
        dcam_basis = ((T_of(c["actual"]["flangeInBase"]) @ X)[:3, 3] - (T_of(photo["flangeInBase"]) @ X)[:3, 3])[:2]
        psi = yaw(c["table"]["pose"]["orientation"]) - yaw(c["baseInWorld"]["orientation"])
        Rs = -np.array([[math.cos(psi), math.sin(psi)], [-math.sin(psi), math.cos(psi)]])  # Basis -> Blatt (Tisch um 180 Grad)
        dcam = Rs @ dcam_basis * 1000
        C = kamerazentrum(d, png)
        L = C - dcam
        e = np.array([d["messung"]["dx_mm"], d["messung"]["dy_mm"]])
        A = e - L
        zeilen.append(dict(pose=pose, versuch=n, ex=e[0], ey=e[1], Lx=L[0], Ly=L[1], Ax=A[0], Ay=A[1]))
        for p in (pfad, png):
            b = p.read_bytes()
            quellen.append(dict(datei=str(p.relative_to(wurzel)), bytes=len(b), sha256=hashlib.sha256(b).hexdigest()))
    (HIER / "csv").mkdir(exist_ok=True)
    with open(HIER / "csv/reihe11_zerlegung.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["pose", "versuch", "ex", "ey", "Lx", "Ly", "Ax", "Ay"])
        w.writeheader()
        for z in zeilen:
            w.writerow({k: (f"{v:.3f}" if isinstance(v, float) else v) for k, v in z.items()})
    with open(HIER / "csv/reihe11_zerlegung_quellen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["datei", "bytes", "sha256"])
        w.writeheader()
        w.writerows(sorted(quellen, key=lambda r: r["datei"]))
    print(len(zeilen), "Versuche (Layer 2)")


if __name__ == "__main__":
    main()
