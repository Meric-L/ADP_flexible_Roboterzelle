#!/usr/bin/env python3
"""Exportiert die Ablaufdiagramme von Kap. 4 aus draw.io und erzeugt die klickbaren Querverweise.

Aufruf (aus latex/):   python3 Bilder/Kap4/drawio_export.py
Optionen:              --quelle <Ordner mit den .drawio>   --aux <PLCM-Thesis.aux>

Je Diagramm <name>.drawio entsteht:
  Bilder/Kap4/<name>.pdf            Export OHNE die Ebene "Verweise" (für LaTeX)
  Bilder/Kap4/<name>_verweise.tex   Lage der Verweise -> \\VBverweis{...} (wird von \\VerweisBild eingelesen)
  <quelle>/<name>.pdf, .drawio.png  Vorschau MIT Verweisen (Nummern aus der .aux)

Die Verweise stehen in draw.io in der Ebene "Verweise" als Textfelder mit den Attributen
art (z. B. "Abb." oder "Abschn.") und ref (LaTeX-Label). Lage und Größe dort ändern, Skript neu laufen lassen.
Ein unsichtbarer Rahmen (id "exportrahmen") legt die Exportgrenzen fest; das Skript setzt ihn selbst
und prüft, dass die PDF-Seite genau dem Rahmen entspricht (sonst stimmen die Verweislagen nicht).

Erstellt mit Claude Opus 5.5 (Anthropic), siehe KI-Hilfsmittel-Verzeichnis.
"""
import argparse
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HIER = Path(__file__).resolve().parent
DIAGRAMME = ["01_Komponentendiagramm_v4", "02_Gesamtablauf_v4", "04_Layer1_Scan_v4",
             "05_Layer2_Messen_v4", "05b_Zentrieren_v4", "06_Ergebnis_v4"]  # Legende ist in der Thesis TikZ
RAND = 12  # px Luft um den Inhalt (Beschriftungen ragen teils über Kästen/Linien hinaus)


def geo(c):
    g = c.find("mxGeometry")
    return {k: float(g.get(k, 0)) for k in ("x", "y", "width", "height")}


def nummern(aux):
    if not aux.exists():
        print("Hinweis: %s fehlt, Vorschau zeigt '?' statt Nummern" % aux)
        return {}
    return dict(re.findall(r"\\newlabel\{([^}]+)\}\{\{([^}]*)\}", aux.read_text(encoding="utf-8", errors="replace")))


def abs_geo(cells, c):
    g = geo(c)
    p = cells.get(c.get("parent"))
    while p is not None and p.get("parent") not in (None, "0") and p.find("mxGeometry") is not None and p.get("vertex"):
        pg = geo(p)
        g["x"] += pg["x"]; g["y"] += pg["y"]
        p = cells.get(p.get("parent"))
    return g


def bearbeiten(pfad, num):
    tree = ET.parse(pfad)
    root = tree.getroot().find(".//root")
    for c in list(root.findall("mxCell")):
        if c.get("id") == "exportrahmen":
            root.remove(c)
    cells = {c.get("id"): c for c in root.iter("mxCell") if c.get("id")}
    for uo in root.findall("UserObject"):
        cells[uo.get("id")] = uo.find("mxCell")

    # Verweise
    refs = []
    for uo in root.findall("UserObject"):
        mc = uo.find("mxCell")
        if mc is None or mc.get("parent") != "verweise" or not uo.get("ref"):
            continue
        uo.set("label", "→ %s %s" % (uo.get("art", "Abb."), num.get(uo.get("ref"), "?")))
        st = dict(kv.split("=", 1) for kv in (mc.get("style") or "").strip(";").split(";") if "=" in kv)
        refs.append((uo, abs_geo(cells, mc), st))

    # Rahmen um alles, was exportiert wird (Ebene 1 und Verweise)
    xs, ys = [], []
    for c in cells.values():
        if c.get("vertex") and c.find("mxGeometry") is not None and c.get("id") not in ("0", "1"):
            g = abs_geo(cells, c)
            if g["width"] or g["height"]:
                xs += [g["x"], g["x"] + g["width"]]; ys += [g["y"], g["y"] + g["height"]]
        if c.get("edge"):
            for p in c.iter("mxPoint"):
                if p.get("as") != "offset":
                    xs.append(float(p.get("x", 0))); ys.append(float(p.get("y", 0)))
    x0, y0 = min(xs) - RAND, min(ys) - RAND
    w, h = max(xs) + RAND - x0, max(ys) + RAND - y0
    rahmen = ET.Element("mxCell", {"id": "exportrahmen", "value": "", "parent": "1", "vertex": "1",
                                   "style": "rounded=0;fillColor=none;strokeColor=none;html=1;movable=0;resizable=0;selectable=0;"})
    ET.SubElement(rahmen, "mxGeometry", {"x": "%g" % x0, "y": "%g" % y0, "width": "%g" % w, "height": "%g" % h, "as": "geometry"})
    root.insert(2, rahmen)  # gleich nach Ebene 1, damit er hinter allem liegt
    tree.write(pfad, encoding="utf-8")

    zeilen = []
    for uo, g, st in refs:
        pad = float(st.get("spacingRight", 0)) + float(st.get("spacing", 0))
        xr = g["x"] + g["width"] - pad - x0
        yc = g["y"] + g["height"] / 2 - y0
        zeilen.append("\\VBverweis{%.2f}{%.2f}{%s}{%s}{%s}%%" % (xr, yc, st.get("fontSize", "11"), uo.get("art", "Abb."), uo.get("ref")))
    return (w, h), zeilen, bool(refs)


def drawio(*args, pflicht=True):
    r = subprocess.run(["drawio", "-x", *args, "--disable-gpu"], capture_output=True, text=True)
    if r.returncode:
        if pflicht:
            sys.exit("drawio-Export fehlgeschlagen: %s\n%s" % (args, r.stderr))
        print("Warnung: Vorschau nicht exportiert: %s" % args[-1])


def seite(pdf):
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    w, h = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", out).groups()
    return float(w), float(h)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quelle", type=Path, default=Path.home() / "Dokumente/ADP Ausarbeitung/Draw Io")
    ap.add_argument("--aux", type=Path, default=HIER.parent.parent / "build/PLCM-Thesis.aux")
    a = ap.parse_args()
    num = nummern(a.aux)
    fehler = False
    for name in DIAGRAMME:
        src = a.quelle / (name + ".drawio")
        (w, h), zeilen, hat_refs = bearbeiten(src, num)
        ziel = HIER / (name + ".pdf")
        drawio("-f", "pdf", "--crop", *(["--layers", "0"] if hat_refs else []), "-o", str(ziel), str(src))
        drawio("-f", "pdf", "--crop", "-o", str(a.quelle / (name + ".pdf")), str(src))
        drawio("-f", "png", "-s", "1.5", "-o", str(a.quelle / (name + ".drawio.png")), str(src), pflicht=False)
        pw, ph = seite(ziel)
        abw = abs(pw / ph - w / h) / (w / h)
        status = "ok" if abw < 0.003 else "FEHLER: Seite %.1fx%.1f pt passt nicht zum Rahmen %.0fx%.0f px" % (pw, ph, w, h)
        fehler |= abw >= 0.003
        alt = HIER / (name + "_verweise.tex")
        if not hat_refs and alt.exists():
            alt.unlink()
            print("  %s entfernt (keine Verweise mehr)" % alt.name)
        if hat_refs:
            (HIER / (name + "_verweise.tex")).write_text(
                "%% Automatisch erzeugt von drawio_export.py aus %s.drawio -- nicht von Hand bearbeiten.\n"
                "%% Rahmen in draw.io-px; je Verweis: rechter Rand und Mitte (px), Schriftgröße (px), Art, Label.\n"
                "\\VBrahmen{%.2f}{%.2f}%%\n%s\n" % (name, w, h, "\n".join(zeilen)), encoding="utf-8")
        print("%-28s %d Verweise  %s" % (name, len(zeilen), status))
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
