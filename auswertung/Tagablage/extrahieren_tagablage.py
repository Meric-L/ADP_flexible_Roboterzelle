"""Ablage direkt auf Tag 3 gegen Ablage auf der Zielscheibe (Layer 2, gleiche Sitzungen).

Liest die Use-Case-Versuche mit place.source == "tag" und der Hand-Kalibrierung
cam_flange@2026-11-10T10:41:51Z-offline. Die Pi-Auswertung findet dort keine Blattmarker; die Abweichung wird
deshalb aus dem Kontrollfoto mit der Messung des Systems bestimmt (seit 12.12.2026, vorher eigene Fotomessung):
  use_case_eval.measure.measure_trial mit reference = client.reference (kind "tag"), genau wie die Pi.
Ergebnis: Lage der Wuerfelmitte zur Tagmitte im Tag-KS, in mm, und Verdrehung (mod 90 Grad).

Reihe 12 (07.12.2026): Die Pi-Auswertung misst dort selbst gegen den Tag; ihre Werte stehen als pi_* zur Gegenprobe daneben.

Zum Vergleich: die Ablagen auf der Zielscheibe (place.source == "centre", Layer 2 = precise) derselben Ordner und Tage,
Werte r/dx/dy direkt aus der Pi-Auswertung (messung.r_mm usw.).

Bewertet wird bei Ablage auf dem Tag r aus dieser Messung (methode "src"), bei der Zielscheibe r aus der
Pi-Auswertung (methode "pi"). Schreibt csv/tagablage.csv, csv/tagablage_kennwerte.csv und csv/tagablage_quellen.csv.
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


def wuerfel_auf_tag(png, d, versuch_json):
    """Wuerfelmitte zur Tagmitte in mm und Verdrehung in Grad mit der Messung des Systems, oder (None, Grund).

    Genau der Aufruf der Pi (vision_server.runner.save_use_case_image): Kalibrierung aus pi.calibration.content
    (tagloc.calibration.load_calibration), Referenz aus den Client-Metadaten (_reference_from_metadata),
    Aufkleber-Versatz des Reihenordners (use_case_eval.live.load_sticker_offset), Messung
    use_case_eval.measure.measure_trial (Tag-Rand, Kanten subpixelgenau)."""
    import tempfile
    from tagloc.calibration import load_calibration
    from use_case_eval.live import load_sticker_offset
    from use_case_eval.measure import measure_trial
    from vision_server.runner.save_use_case_image import _reference_from_metadata

    inhalt = (d.get("pi", {}).get("calibration") or {}).get("content")
    if not inhalt:
        return None, "keine Kalibrierung in der Versuchs-JSON"
    with tempfile.TemporaryDirectory() as tmp:
        kal_pfad = Path(tmp) / "kalibrierung.json"
        kal_pfad.write_text(json.dumps(inhalt), encoding="utf-8")
        kal = load_calibration(kal_pfad)
    referenz = _reference_from_metadata(json.dumps(d.get("client", {})))
    if referenz is None:
        return None, "keine Tag-Referenz in den Metadaten"
    bild = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
    if bild is None:
        return None, "Kontrollfoto fehlt"
    m = measure_trial(bild, kal, load_sticker_offset(versuch_json.parent), reference=referenz)
    if not m.ok:
        return None, m.grund
    return dict(dx_mm=m.dx_mm, dy_mm=m.dy_mm, r_mm=m.r_mm, dtheta_deg=m.dtheta_deg,
                kamerahoehe_mm=m.camera_height_mm), ""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--daten", default=os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten"))
    p.add_argument("--adp-src", default=str(HIER.parents[1] / "src"), help="src/ dieses Repos (Systemcode)")
    p.add_argument("--out", default=str(HIER / "csv"))
    a = p.parse_args()
    daten = Path(a.daten).expanduser()
    sys.path.insert(0, str(Path(a.adp_src).expanduser()))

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
                werte, grund = wuerfel_auf_tag(png, d, f)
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
            else:  # Ablage auf dem Tag: Messung des Systems (src) auf dem Kontrollfoto
                z["methode"], z["r_bewertet_mm"] = "src", (werte or {}).get("r_mm")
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
        w.writerow(["ziel", "n", "min_mm", "median_mm", "mittel_mm", "max_mm", "n_src", "n_pi"])
        for ziel in ("tag", "centre"):
            r = np.array([z["r_bewertet_mm"] for z in zeilen if z["ziel"] == ziel and z["gueltig"]], float)
            meth = [z["methode"] for z in zeilen if z["ziel"] == ziel and z["gueltig"]]
            w.writerow([ziel, len(r), f"{r.min():.2f}", f"{np.median(r):.2f}", f"{r.mean():.2f}", f"{r.max():.2f}",
                        meth.count("src"), meth.count("pi")])
            print(ziel, len(r), r.min(), np.median(r), r.max())
    with open(out / "tagablage_quellen.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["datei", "bytes", "sha256"])
        for q in quellen:
            w.writerow([q.relative_to(daten).as_posix(), q.stat().st_size, hashlib.sha256(q.read_bytes()).hexdigest()])


if __name__ == "__main__":
    main()
