"""Extrahiert die vom System gemessene Modullage (Tisch, Roboterbasis) der Reihe 11 aus den Versuchs-JSON.

Ausgabe: csv/reihe11_lage.csv (eine Zeile je verwendetem Versuch) und csv/reihe11_quellen.csv
(Pfad, Groesse, SHA-256). Das Plotskript liest nur diese CSVs.
Verschiedene Messungen: Je (Pose, Layer) zaehlt ein Versuch nur als neue Messung, wenn sein Schluessel
noch nicht in einem zeitlich frueheren Versuch derselben Pose und desselben Layers vorkam.
Schluessel Layer 2 = Tischpose (x, y, Quaternion) bitgleich; Layer 1 = Tischpose und Basispose bitgleich.
Versuch 41 (Metadaten von Pose 4) wird ausgeklammert.
Regel "Basis ohne eigenen Scan": Ein Layer-1-Versuch, dessen baseInWorld (x, y, Quaternion) bitgleich mit dem des zeitlich
vorangehenden Layer-2-Versuchs ist (ordnerübergreifend), hat die Basis nicht neu gescannt und wird ausgeschlossen (trifft Versuch 75).
Tischlage relativ zur Roboterbasis: T_Basis_Tisch = inv(baseInWorld) * table.pose (rel_*-Spalten, Hauptgroesse der Auswertung).
Pose 3 (pose1_v001-010), Layer 2: Tisch nach Versuch 8 (11:20:48) angestossen; Versuche 9 und 10 (Dateien 010 und 009, spaeter
gespeichert) sind Lage "3b", Versuche 6-8 und Layer 1 (Versuche 1-5) Lage "3a". Rohwerte bleiben unveraendert.
"""
import os
import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
REIHE = "02_use_case_reihen/main_use-case/reihe_011"
ORDNER = {  # Ordner -> (laufende Nummer in zeitlicher Reihenfolge, Beschriftung)
    "r10_pose1_neu_v065-074": ("1", "1"),
    "r10_pose1_180grad_v075-086": ("2", "2"),
    "pose1_v001-010": ("3", "3"),
    "pose2_v011-020": ("4", "4"),
    "pose3_v021-030": ("5", "5"),
    "pose4_v031-040": ("6", "6"),
    "pose5_v041-050": ("7", "7"),
}
AUSGEKLAMMERT = {41}
ANGESTOSSEN_ORDNER, ANGESTOSSEN_NACH = "pose1_v001-010", "2026-11-27T11:20:48"  # danach (Layer 2) Lage 3b
LAYER = {"coarse": 1, "precise": 2}
SPALTEN = ["pose", "pose_label", "ordner", "datei", "versuch", "gespeichert", "layer", "frame_timestamp",
           "tisch_x_m", "tisch_y_m", "tisch_yaw_deg", "basis_x_m", "basis_y_m", "basis_yaw_deg",
           "rel_x_m", "rel_y_m", "rel_yaw_deg",
           "hebel_mm", "messung_nr", "neue_messung"]
SPALTEN_ABLAGE = ["pose", "pose_label", "ordner", "datei", "versuch", "gespeichert", "layer",
                  "dx_mm", "dy_mm", "dtheta_deg", "r_mm", "rel_yaw_deg", "tisch_yaw_deg",
                  "basis_x_mm", "basis_y_mm", "ziel_x_mm", "ziel_y_mm", "tag_x_mm", "tag_y_mm"]
TAGMAP = HIER.parent / "Rauschen/systemcode_3165885/config/tagmap.json"
KAMERAPOSE = HIER.parent / "Rauschen/csv/kamerapose_layer1.csv"
WELTTAGS = (583, 584, 585, 586)


def yaw(q):
    return math.degrees(2 * math.atan2(q[2], q[3]))


def raum(zeilen, quellen, wurzel):
    """csv/reihe11_raum.csv: Weltraster fuer die Raumskizze (Welt-Tags, Deckenkamera, Roboter, Tische), Millimeter."""
    out = []
    tm = TAGMAP.read_bytes()
    for t in json.loads(tm)["tags"]:
        if t["tagId"] in WELTTAGS:
            p = t["poseInWorld"]["position"]
            out.append(dict(typ="tag", name=str(t["tagId"]), x_mm=1000 * p[0], y_mm=1000 * p[1], breite_mm=1000 * t["sizeM"]))
    kam = [r for r in csv.DictReader(open(KAMERAPOSE, newline="", encoding="utf-8")) if r["loeser"] == "joint"]
    out.append(dict(typ="kamera", name="Deckenkamera", n=len(kam),
                    x_mm=sum(float(r["x_mm"]) for r in kam) / len(kam), y_mm=sum(float(r["y_mm"]) for r in kam) / len(kam)))
    l2 = [z for z in zeilen if z["layer"] == 2]
    out.append(dict(typ="roboter", name="Roboter", n=len(l2),
                    x_mm=1000 * sum(z["basis_x_m"] for z in l2) / len(l2), y_mm=1000 * sum(z["basis_y_m"] for z in l2) / len(l2),
                    yaw_deg=math.degrees(math.atan2(sum(math.sin(math.radians(z["basis_yaw_deg"])) for z in l2),
                                                    sum(math.cos(math.radians(z["basis_yaw_deg"])) for z in l2)))))
    for lage in ("1", "2", "3a", "4", "5", "6", "7"):  # 3b nicht gezeichnet (README)
        zz = [z for z in l2 if z["pose_label"] == lage]
        if not zz:
            continue
        gr = zz[0]["tisch_gr_mm"]
        out.append(dict(typ="tisch", name=lage, n=len(zz), x_mm=1000 * sum(z["tisch_x_m"] for z in zz) / len(zz),
                        y_mm=1000 * sum(z["tisch_y_m"] for z in zz) / len(zz),
                        yaw_deg=math.degrees(math.atan2(sum(math.sin(math.radians(z["tisch_yaw_deg"])) for z in zz),
                                                        sum(math.cos(math.radians(z["tisch_yaw_deg"])) for z in zz))),
                        breite_mm=1000 * gr[0], tiefe_mm=1000 * gr[1]))
    for lage in ("1", "2", "3a", "4", "5", "6", "7"):  # Ablagemittelpunkt und Modul-Tag 3 je Lage (Mittel Layer 2, Welt)
        zz = [z for z in l2 if z["pose_label"] == lage]
        for typ, k in (("ablageziel", "ziel"), ("modultag", "tag")):
            out.append(dict(typ=typ, name=lage, n=len(zz), x_mm=sum(z[k + "_x_mm"] for z in zz) / len(zz),
                            y_mm=sum(z[k + "_y_mm"] for z in zz) / len(zz)))
    with open(HIER / "csv/reihe11_raum.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["typ", "name", "n", "x_mm", "y_mm", "yaw_deg", "breite_mm", "tiefe_mm"])
        w.writeheader()
        w.writerows(out)
    for p in (TAGMAP, KAMERAPOSE):  # Repo-Dateien (Pfad relativ zur Repo-Wurzel)
        b = p.read_bytes()
        quellen.append(dict(datei="[Repo] " + str(p.relative_to(HIER.parent)), bytes=len(b), sha256=hashlib.sha256(b).hexdigest()))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--daten", default=os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten"), help="Wurzel der Messdaten")
    wurzel = Path(ap.parse_args().daten).expanduser()
    basis = wurzel / REIHE
    zeilen, quellen = [], []
    alle = {}  # ordner -> Eintraege
    for ordner, (pose, label) in ORDNER.items():
        eintraege = alle[ordner] = []
        for pfad in sorted((basis / ordner).glob("versuch_*.json")):
            roh = pfad.read_bytes()
            d = json.loads(roh)
            if d["versuch"] in AUSGEKLAMMERT or int(pfad.stem.split("_")[1]) in AUSGEKLAMMERT:
                continue
            if not d["messung"]["ok"]:
                sys.exit(f"messung.ok ist nicht True: {pfad}")
            c = d["client"]
            t, b = c["table"]["pose"], c["baseInWorld"]
            layer = LAYER[c["table"]["precision"]]
            # Platzierpunkt (Tischmitte, place.source=centre) aus Basis-KS in Welt; Hebel = Abstand zum Tisch-Ursprung
            pb, psi = c["plan"]["placeInBase"], math.radians(yaw(b["orientation"]))
            px = b["position"][0] + math.cos(psi) * pb[0] - math.sin(psi) * pb[1]
            py = b["position"][1] + math.sin(psi) * pb[0] + math.cos(psi) * pb[1]
            tag3 = next(x for x in c["tagPositions"] if x["tagId"] == 3)["position"]  # Modul-Tag des Tisches, gemessen (Welt)
            hebel = 1000 * math.hypot(px - t["position"][0], py - t["position"][1])
            dx, dy = t["position"][0] - b["position"][0], t["position"][1] - b["position"][1]
            rel_yaw = (yaw(t["orientation"]) - yaw(b["orientation"]) + 180) % 360 - 180
            lage = label
            if ordner == ANGESTOSSEN_ORDNER and layer == 2:
                lage = "3b" if d["gespeichert"] > ANGESTOSSEN_NACH else "3a"
            elif ordner == ANGESTOSSEN_ORDNER:
                lage = "3a"
            schluessel = (tuple(t["position"][:2]), tuple(t["orientation"]))
            if layer == 1:
                schluessel += (tuple(b["position"][:2]), tuple(b["orientation"]))
            eintraege.append((d["gespeichert"], schluessel, (tuple(b["position"][:2]), tuple(b["orientation"])), dict(
                pose=pose, pose_label=lage, ordner=ordner, datei=pfad.name, versuch=d["versuch"],
                gespeichert=d["gespeichert"], layer=layer, frame_timestamp=d["pi"]["frame_timestamp"],
                tisch_x_m=t["position"][0], tisch_y_m=t["position"][1], tisch_yaw_deg=yaw(t["orientation"]),
                basis_x_m=b["position"][0], basis_y_m=b["position"][1], basis_yaw_deg=yaw(b["orientation"]),
                rel_x_m=math.cos(psi) * dx + math.sin(psi) * dy, rel_y_m=-math.sin(psi) * dx + math.cos(psi) * dy,
                rel_yaw_deg=rel_yaw, hebel_mm=hebel,
                basis_x_mm=1000 * b["position"][0], basis_y_mm=1000 * b["position"][1], ziel_x_mm=1000 * px, ziel_y_mm=1000 * py,
                tag_x_mm=1000 * tag3[0], tag_y_mm=1000 * tag3[1],
                dx_mm=d["messung"]["dx_mm"], dy_mm=d["messung"]["dy_mm"], dtheta_deg=d["messung"]["dtheta_deg"],
                r_mm=d["messung"]["r_mm"], tisch_gr_mm=c["place"]["measurement"]["size"])))
            quellen.append(dict(datei=str(pfad.relative_to(wurzel)), bytes=len(roh),
                                sha256=hashlib.sha256(roh).hexdigest()))
    # Regel "Basis ohne eigenen Scan" (zeitlich ueber alle Ordner)
    zeitlich = sorted((e + (o,) for o, es in alle.items() for e in es), key=lambda e: e[0])
    ausgeschlossen, letzte_l2_basis = set(), None
    for g, _, bkey, z, o in zeitlich:
        if z["layer"] == 2:
            letzte_l2_basis = bkey
        elif bkey == letzte_l2_basis:
            ausgeschlossen.add((o, z["datei"]))
    print("Ausgeschlossen (Basis bitgleich mit vorherigem Layer-2-Versuch):",
          [(o, d_, next(z["versuch"] for _, _, _, z, oo in zeitlich if oo == o and z["datei"] == d_)) for o, d_ in sorted(ausgeschlossen)])
    for ordner, (pose, label) in ORDNER.items():
        eintraege = sorted(alle[ordner], key=lambda e: e[0])
        bekannt = {}
        for _, schl, _, z in eintraege:
            if (ordner, z["datei"]) in ausgeschlossen:
                continue
            k = bekannt.setdefault((z["layer"], z["pose_label"]), {})
            z["neue_messung"] = int(schl not in k)
            z["messung_nr"] = k.setdefault(schl, len(k) + 1)
            zeilen.append(z)
    (HIER / "csv").mkdir(exist_ok=True)
    with open(HIER / "csv/reihe11_lage.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, SPALTEN, extrasaction="ignore")
        w.writeheader()
        w.writerows(zeilen)
    # Ablagefehler im Blatt-KS (messung.dx_mm/dy_mm/dtheta_deg/r_mm), alle verwendeten Versuche (nicht nur neue Messungen)
    with open(HIER / "csv/reihe11_ablage.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, SPALTEN_ABLAGE, extrasaction="ignore")
        w.writeheader()
        w.writerows(zeilen)
    raum(zeilen, quellen, wurzel)
    with open(HIER / "csv/reihe11_quellen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["datei", "bytes", "sha256"])
        w.writeheader()
        w.writerows(sorted(quellen, key=lambda r: r["datei"]))
    print(len(zeilen), "Versuche")
    for ordner, (pose, _) in ORDNER.items():
        for layer in (1, 2):
            zz = [z for z in zeilen if z["pose"] == pose and z["layer"] == layer]  # 3a/3b gemeinsam
            print(f"  Pose {pose} L{layer}: {len(zz)} Versuche, {sum(z['neue_messung'] for z in zz)} verschiedene Messungen")


if __name__ == "__main__":
    main()
