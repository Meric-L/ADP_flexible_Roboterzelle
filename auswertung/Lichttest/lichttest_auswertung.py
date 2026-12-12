#!/usr/bin/env python3
"""
Auswertung der Lichttests zur AprilTag-Erkennung (Decken- und Handkamera).

Liest pro Kamera die Messreihe (stufe_XXX.json + stufe_XXX_bild_01.png) ein,
schreibt eine CSV mit allen Kennwerten pro Stufe und erzeugt die Grafiken:

  - helligkeit_kompakt_kontrast.png  Tag-Ausschnitte beider Kameras (hell -> dunkel)
                                     mit Michelson-Kontrast erste -> letzte Stufe
  - plot_erkennungsrate_stufen.png   Erkennungsrate je Stufe
  - plot_decision_margin_stufen.png  Decision Margin je Stufe (Fehlerbalken = SD)
  - plot_michelson_stufen.png        Michelson-Kontrast je Stufe (Fehlerbalken = SD)
  - plot_jitter_xy_stufen.png        Positionsjitter in x-y je Stufe
  - tag_<kamera>_stufe1.png          Tag-Ausschnitt bei maximaler Helligkeit

Aufruf:
  python lichttest_auswertung.py --decke Decke/reihe_004 --hand Hand/reihe_003 --out ergebnisse

Benoetigt: numpy, matplotlib, pillow
"""
import argparse
import csv
import glob
import json
import math
import os
import statistics as st

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
from PIL import Image

# ---------------------------------------------------------------- Layout
FARBE = {"Deckenkamera": "#5CB85C", "Handkamera": "#F2B632"}
MARKER = {"Deckenkamera": "o", "Handkamera": "s"}
TEXT = "#000323"


# ---------------------------------------------------------------- Einlesen
def _bezeichnung(level):
    try:
        return float(level["label"])
    except (TypeError, ValueError):
        return level["percent"]


def lade_reihe(ordner, kamera):
    """Liest alle Stufen einer Messreihe und berechnet die Kennwerte."""
    stufen = []
    for pfad in sorted(glob.glob(os.path.join(ordner, "stufe_*.json"))):
        with open(pfad, encoding="utf-8") as f:
            d = json.load(f)
        s = d["summary"]
        frames = d["frames"]

        weiss = [fr["contrast"]["white"] for fr in frames if fr.get("contrast")]
        schwarz = [fr["contrast"]["black"] for fr in frames if fr.get("contrast")]
        michelson = [fr["contrast"]["michelson"] for fr in frames if fr.get("contrast")]
        sx, sy, sz = s["poseJitter"]["positionSdMm"]
        belichtung = (d["camera"].get("exposureStart") or {}).get("values") or {}

        stufen.append({
            "kamera": kamera,
            "reihe": d["reihe"],
            "stufe": d["stufe"],
            # manuell vergebene Stufenbezeichnung (kein Messwert!). Je nach Reihe steht sie
            # in "label" (Handkamera) oder in "percent" (Deckenkamera).
            "bezeichnung_pct": _bezeichnung(d["level"]),
            "start": d["startedAt"],
            "frames": s["framesUsed"],
            "tag_id": d["tagId"],
            # Erkennung
            "apriltag_erkannt": s["apriltag"]["detected"],
            "apriltag_erkennungsrate_pct": 100 * s["apriltag"]["detectionRate"],
            "aruco_erkannt": s["aruco"]["detected"],
            "aruco_erkennungsrate_pct": 100 * s["aruco"]["detectionRate"],
            "hamming_mittel": s["apriltag"]["hamming"]["mean"],
            "decision_margin_mittel": s["apriltag"]["decisionMargin"]["mean"],
            "decision_margin_sd": s["apriltag"]["decisionMargin"]["sd"],
            # Grauwerte im Tag (0-255)
            "weiss_mittel": st.mean(weiss),
            "schwarz_mittel": st.mean(schwarz),
            "differenz_w_minus_s": st.mean(weiss) - st.mean(schwarz),
            "michelson_mittel": st.mean(michelson),
            "michelson_sd": st.stdev(michelson),
            "bild_mittelwert": s["imageMean"]["mean"],
            # Pose
            "abstand_m": s["poseJitter"]["meanDistanceM"],
            "jitter_x_mm": sx,
            "jitter_y_mm": sy,
            "jitter_z_mm": sz,
            "jitter_xy_mm": math.hypot(sx, sy),
            "aruco_reprojektionsfehler_px": s["aruco"]["reprojectionErrorPx"]["mean"],
            # Kamera-Belichtung (nur Pi-Kamera, RealSense speichert nichts)
            "belichtungszeit_us": belichtung.get("ExposureTime"),
            "analog_gain": belichtung.get("AnalogueGain"),
            "lux_schaetzung_kamera": belichtung.get("Lux"),
            # fuer die Grafiken, nicht in der CSV
            "_bild": os.path.join(ordner, d["images"][0]),
            "_ecken": frames[0]["apriltag"]["cornersPx"],
        })

    # relative Werte bezogen auf Stufe 1
    ref = stufen[0]
    for z in stufen:
        z["weiss_rel_pct"] = 100 * z["weiss_mittel"] / ref["weiss_mittel"]
        z["schwarz_rel_pct"] = 100 * z["schwarz_mittel"] / ref["schwarz_mittel"]
        if ref["lux_schaetzung_kamera"]:
            z["lux_rel_pct"] = 100 * z["lux_schaetzung_kamera"] / ref["lux_schaetzung_kamera"]
        else:
            z["lux_rel_pct"] = None
    return stufen


def tag_ausschnitt(zeile, faktor=1.3):
    """Quadratischer Ausschnitt um den Tag (halbe Kantenlaenge = faktor * Taggroesse)."""
    img = Image.open(zeile["_bild"]).convert("RGB")
    c = np.array(zeile["_ecken"])
    cx, cy = c.mean(axis=0)
    h = (c.max(axis=0) - c.min(axis=0)).max() * faktor
    return img.crop((int(cx - h), int(cy - h), int(cx + h), int(cy + h)))


# ---------------------------------------------------------------- CSV
def schreibe_csv(alle, pfad):
    spalten = [k for k in alle[0] if not k.startswith("_")]
    with open(pfad, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=spalten, extrasaction="ignore")
        w.writeheader()
        for z in alle:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in z.items()})


# ---------------------------------------------------------------- Grafiken
def komma(fmt):
    return FuncFormatter(lambda v, p: format(v, fmt).replace(".", ","))


def grafik_kompakt(reihen, pfad):
    """Tag-Ausschnitte beider Kameras nebeneinander, oben Decke, unten Hand."""
    n = max(len(r) for r in reihen.values())
    fig = plt.figure(figsize=(7.2, 2.75))
    L, R = 0.155, 0.80
    tw = (R - L) / n
    th = tw * 7.2 / 2.75

    bar = fig.add_axes([L, 0.86, R - L, 0.035])
    bar.imshow(np.linspace(0, 1, 256)[None, :], aspect="auto",
               cmap=LinearSegmentedColormap.from_list("hd", ["#ffffff", TEXT]))
    bar.set_xticks([]); bar.set_yticks([])
    for s in bar.spines.values():
        s.set_color(TEXT); s.set_linewidth(0.6)
    fig.text(L, 0.92, "Stufe 1", fontsize=8, color=TEXT, va="bottom", fontweight="bold")
    fig.text((L + R) / 2, 0.92, "abnehmende Helligkeit →", fontsize=8, color=TEXT, va="bottom", ha="center")

    for k, (kamera, stufen) in enumerate(reihen.items()):
        y = 0.80 - th - k * (th + 0.04)
        fig.text(L - 0.015, y + th / 2, kamera, fontsize=8.5, fontweight="bold", color=TEXT, ha="right", va="center")
        for i, z in enumerate(stufen):
            a = fig.add_axes([L + i * tw + tw * 0.04, y, tw * 0.92, th * 0.92])
            a.imshow(tag_ausschnitt(z).resize((200, 200)))
            a.set_xticks([]); a.set_yticks([])
            for s in a.spines.values():
                s.set_visible(False)
        txt = f"{stufen[0]['michelson_mittel']:.2f} → {stufen[-1]['michelson_mittel']:.2f}".replace(".", ",")
        fig.text(R + 0.02, y + th / 2 + 0.005, "gemessener Kontrast", fontsize=7.5, color=TEXT, va="bottom")
        fig.text(R + 0.02, y + th / 2, txt, fontsize=9, fontweight="bold", color=TEXT, va="top")

    fig.savefig(pfad, dpi=300, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)


def grafik_stufen(reihen, schluessel, titel, ylabel, pfad, ylim=None, log=False, fehler=None, legende="lower right"):
    """Ein Kennwert ueber der Stufe, beide Kameras in einem Plot."""
    fig, ax = plt.subplots(figsize=(3.6, 2.6))
    for kamera, stufen in reihen.items():
        x = [z["stufe"] for z in stufen]
        y = [z[schluessel] for z in stufen]
        yerr = [z[fehler] for z in stufen] if fehler else None
        # bei identischen Kurven (Erkennungsrate) die Deckenkamera breiter zeichnen
        breit = schluessel.endswith("erkennungsrate_pct") and kamera == "Deckenkamera"
        ax.errorbar(x, y, yerr=yerr, fmt=MARKER[kamera] + "-", color=FARBE[kamera],
                    ms=10 if breit else 5, lw=4 if breit else 1.5,
                    mec=TEXT, mew=0.5, capsize=2, elinewidth=0.8, label=kamera)
    if log:
        ax.set_yscale("log")
        ax.set_yticks([0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1])
        ax.minorticks_off()
    if ylim:
        ax.set_ylim(*ylim)
    ax.yaxis.set_major_formatter(komma("g"))
    if schluessel.startswith("michelson"):
        ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    stufen_max = max(len(s) for s in reihen.values())
    ax.set_xticks(range(1, stufen_max + 1))
    ax.set_xlim(0.6, stufen_max + 0.4)
    ax.set_xlabel("Stufe  (abnehmende Helligkeit →)", fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    ax.set_title(titel, fontsize=9, fontweight="bold", color=TEXT, loc="left")
    ax.tick_params(labelsize=7, colors=TEXT)
    ax.grid(alpha=0.25, lw=0.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=7, frameon=False, loc=legende)
    fig.tight_layout()
    fig.savefig(pfad, dpi=300, bbox_inches="tight", pad_inches=0.04, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- Hauptprogramm
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--decke", required=True, help="Ordner der Deckenkamera-Reihe (z. B. Decke/reihe_004)")
    p.add_argument("--hand", required=True, help="Ordner der Handkamera-Reihe (z. B. Hand/reihe_003)")
    p.add_argument("--out", default="ergebnisse", help="Ausgabeordner")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)

    reihen = {"Deckenkamera": lade_reihe(a.decke, "Deckenkamera"),
              "Handkamera": lade_reihe(a.hand, "Handkamera")}

    schreibe_csv(reihen["Deckenkamera"] + reihen["Handkamera"], os.path.join(a.out, "lichttest_messdaten.csv"))

    grafik_kompakt(reihen, os.path.join(a.out, "helligkeit_kompakt_kontrast.png"))
    grafik_stufen(reihen, "apriltag_erkennungsrate_pct", "Erkennungsrate", "Erkennungsrate [%]",
                  os.path.join(a.out, "plot_erkennungsrate_stufen.png"), ylim=(0, 105), legende="lower left")
    grafik_stufen(reihen, "decision_margin_mittel", "Decision Margin", "Decision Margin",
                  os.path.join(a.out, "plot_decision_margin_stufen.png"), ylim=(0, 100), fehler="decision_margin_sd")
    grafik_stufen(reihen, "michelson_mittel", "Michelson-Kontrast", "Michelson-Kontrast",
                  os.path.join(a.out, "plot_michelson_stufen.png"), ylim=(0, 1), fehler="michelson_sd")
    grafik_stufen(reihen, "jitter_xy_mm", "Positionsjitter x-y", "Jitter σ$_{xy}$ [mm]",
                  os.path.join(a.out, "plot_jitter_xy_stufen.png"), ylim=(0.01, 1.3), log=True)

    for kamera, stufen in reihen.items():
        tag_ausschnitt(stufen[0]).save(os.path.join(a.out, f"tag_{kamera.lower()}_stufe1.png"))

    print(f"Fertig. Ergebnisse in: {os.path.abspath(a.out)}")


if __name__ == "__main__":
    main()
