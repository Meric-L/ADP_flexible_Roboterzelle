"""Abbildungen zur Güte der Handkamera-Kalibrierung (Layer 2). Liest nur die CSVs aus csv/
(erzeugt von extrahieren_kalibrierung.py).

  distanzstuecke.pdf   Distanzstück-Test, gemessen - Soll: (a) Tiefe, (b) seitlich x/y (nur Intrinsik)
  drehtest.pdf         Extrinsik: Drehtest um die optische Achse, Blattmitte in Roboterbasis je Arbeitsabstand

Die Rechenfunktionen (rechnen_*) werden auch von tabelle_kalibrierung.py benutzt.
"""
import csv
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import GRAU, KOMP_FARBE, KOMP_RAND, LAYER_FARBE, LAYER_RAND, LAYER_PASTELL, figur, speichern  # noqa: E402

CSV = HIER / "csv"
OUT = HIER / "abbildungen"


def lesen(name):
    with open(CSV / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def komma(x, n=2, vorzeichen=False):
    s = f"{x:+.{n}f}" if vorzeichen else f"{x:.{n}f}"
    return s.replace(".", ",").replace("-", "−") if vorzeichen else s.replace(".", ",")


# ---------- Rechnung ----------

def _zeilen(d, panel, serie=None):
    return [r for r in d if r["panel"] == panel and (serie is None or r["serie"] == serie)]


def rechnen_tiefe(d):
    """Tiefe: Maßstabsfehler in % = Gerade durch den Ursprung (Bezug 19,9 mm) durch die relativen Schritte."""
    z = [r for r in _zeilen(d, "tiefe") if r["bezug"] == "0"]
    s = np.array([[float(r["soll_mm"]), float(r["gemessen_mm"])] for r in z])
    return (s[:, 0] @ s[:, 1] / (s[:, 0] @ s[:, 0]) - 1) * 100


def rechnen_seitlich(d, serie):
    """Seitlich: Maßstabsfehler in % = Steigung der Geraden (relative Lage gegen Soll, freier Achsenabschnitt) - 1;
    Rest = RMS der Abweichungen zur Geraden (mm). Nur Distanzstück-Lagen mit im_massstab = 1 (Anschlag ohne Sollwert)."""
    z = [r for r in _zeilen(d, "seitlich", serie) if r["im_massstab"] == "1"]
    soll = np.array([float(r["soll_mm"]) for r in z])
    gem = np.array([float(r["gemessen_mm"]) for r in z])
    a, b = np.polyfit(soll, gem, 1)
    return (a - 1) * 100, float(np.sqrt(np.mean((gem - (a * soll + b)) ** 2)))


def rechnen_anschlag(d, serie):
    """Rückkehr an den Anschlag in mm (letzte minus erste Anschlag-Lage entlang der Verschiebeachse)."""
    return float(_zeilen(d, "anschlag", serie)[0]["gemessen_mm"])


def kreis(p):
    """Algebraische Kreisanpassung (Kåsa): Mittelpunkt, Radius, RMS der Radialabweichung."""
    A = np.c_[2 * p, np.ones(len(p))]
    s = np.linalg.lstsq(A, (p ** 2).sum(1), rcond=None)[0]
    c = s[:2]
    r = float(np.sqrt(s[2] + c @ c))
    return c, r, float(np.sqrt(np.mean((np.linalg.norm(p - c, axis=1) - r) ** 2)))


# Auffaelliger Einzelwert, nur markiert, nicht aus der Rechnung genommen (Reihe, Winkel in Grad)
AUSREISSER = {("902", 120.0)}


def rechnen_drehtest(dreh):
    """Je Reihe: Abweichung der Blattmitte vom Mittel in x/y der Roboterbasis (die Kamera blickt in allen Reihen
    annähernd senkrecht nach unten, Blickrichtung ~ -z der Basis, Abweichung bis 4,9 Grad), RMS-Abstand der Punkte vom Mittelpunkt
    (bei einem reinen Hand-Auge-Fehler = Kreisradius), Hauptachsen der Punktwolke, Kippen der Blattnormale
    (Kreisradius der Normalenprojektion in Grad, Kasa-Anpassung)."""
    out = {}
    for reihe in sorted({r["reihe"] for r in dreh}):
        z = [r for r in dreh if r["reihe"] == reihe]
        g = lambda *n: np.array([[float(r[k]) for k in n] for r in z])
        P = g("blattmitte_x_mm", "blattmitte_y_mm", "blattmitte_z_mm")
        N = g("normale_x", "normale_y", "normale_z")
        w = g("ref_wx", "ref_wy", "ref_wz")[0]
        d = P - P.mean(0)
        xy = d[:, :2]
        abst = np.linalg.norm(xy, axis=1)
        eig = np.sqrt(np.linalg.eigvalsh(np.cov(xy.T)))
        cn, rn, rmsn = kreis(N[:, :2])
        winkel = g("winkel_deg")[:, 0]
        out[reihe] = dict(winkel=winkel, xy=xy, axial=d @ w, rms_abstand=float(np.sqrt(np.mean(abst ** 2))),
                          achse_klein=float(eig[0]), achse_gross=float(eig[1]),
                          blick_abw_deg=float(np.degrees(np.arccos(abs(w[2])))),
                          kipp=float(np.degrees(np.arcsin(rn))), kipp_rms=float(np.degrees(rmsn)),
                          ausreisser=[i for i, a in enumerate(winkel) if (reihe, float(a)) in AUSREISSER],
                          hoehe=float(g("hoehe_mm").mean()), abstand=float(g("abstand_z_mm").mean()), n=len(z))
    return out


# ---------- Abbildungen ----------

def abb_distanzstuecke(d):
    fig, axs = figur(0.36, ncols=2, sharey=True)
    titel = ("(a) Tiefe, relativ", "(b) Seitlich, relativ")
    for ax, t in zip(axs, titel):
        ax.axhline(0, color=GRAU, lw=0.8)
        ax.set_title(t, fontsize=9)
        ax.set_xlabel("Lage des Distanzstücks in mm", fontsize=8)
    farben = {"tiefe": (LAYER_FARBE[2], LAYER_RAND[2]),
              "x": (KOMP_FARBE["AchseX"], KOMP_RAND["AchseX"]),
              "y": (KOMP_FARBE["AchseY"], KOMP_RAND["AchseY"])}
    for ax, panel, serien in ((axs[0], "tiefe", (("tiefe", "o", None),)),
                              (axs[1], "seitlich", (("x", "o", "x"), ("y", "s", "y")))):
        for serie, marker, label in serien:
            z = _zeilen(d, panel, serie)
            ja = [r for r in z if r.get("im_massstab", "1") == "1"]
            nein = [r for r in z if r.get("im_massstab", "1") != "1"]
            ax.scatter([float(r["lage_soll_mm"]) for r in ja], [float(r["abweichung_mm"]) for r in ja], marker=marker, label=label,
                       s=30, color=farben[serie][0], edgecolor=farben[serie][1], linewidth=0.7, zorder=3)
            if nein:
                ax.scatter([float(r["lage_soll_mm"]) for r in nein], [float(r["abweichung_mm"]) for r in nein], marker=marker,
                           label=f"{label}, Brett verdreht", s=30, facecolor="white", edgecolor=farben[serie][1],
                           linewidth=0.9, zorder=3)
        xs = sorted({float(r["lage_soll_mm"]) for r in _zeilen(d, panel)})
        ax.set_xticks(xs)
        ax.tick_params(labelsize=9)
        ax.set_xlim(min(xs) - 8, max(xs) + 8)
    axs[1].legend(loc="upper left", fontsize=9, frameon=True, framealpha=1, edgecolor=GRAU, fancybox=False)
    axs[0].set_ylabel("gemessen − Soll in mm")
    speichern(fig, OUT, "distanzstuecke")
    return fig


def abb_drehtest(dreh):
    d = rechnen_drehtest(dreh)
    reihen = sorted(d, key=lambda r: d[r]["hoehe"])
    fig, axs = figur(0.52, ncols=len(reihen), sharex=True, sharey=True)
    lim = max(np.abs(d[r]["xy"]).max() for r in reihen) * 1.3
    for ax, r in zip(axs, reihen):
        e = d[r]
        ax.axhline(0, color=GRAU, lw=0.5)
        ax.axvline(0, color=GRAU, lw=0.5)
        o = np.argsort(e["winkel"])  # Bahn in Winkelreihenfolge, geschlossen
        bahn = e["xy"][np.r_[o, o[0]]]
        ax.plot(*bahn.T, color=LAYER_RAND[2], lw=0.8, zorder=2)
        ax.scatter(*e["xy"].T, s=16, color=LAYER_FARBE[2], edgecolor=LAYER_RAND[2], linewidth=0.5, zorder=3)
        i0 = int(np.argmin(np.abs(e["winkel"])))
        ax.scatter(*e["xy"][i0], s=34, marker="D", color=LAYER_FARBE[2], edgecolor="black", linewidth=0.8, zorder=4)
        for i in e["ausreisser"]:
            ax.scatter(*e["xy"][i], s=70, facecolor="none", edgecolor=KOMP_RAND["AchseX"], linewidth=1.0, zorder=5)
            ax.annotate(f"{komma(e['winkel'][i], 0)} Grad", e["xy"][i], xytext=(6, -10), textcoords="offset points",
                        fontsize=8, color=KOMP_RAND["AchseX"])
        ax.set_title(f"Abstand {komma(e['hoehe'], 0)} mm", fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlabel("Δx in mm")
    axs[0].set_ylabel("Δy in mm")
    axs[0].set_xlim(-lim, lim)
    axs[0].set_ylim(-lim, lim)
    speichern(fig, OUT, "drehtest")
    return fig


def main():
    d, dreh = lesen("distanzstuecke.csv"), lesen("drehtest_versuche.csv")
    abb_distanzstuecke(d)
    abb_drehtest(dreh)
    # Kennzahlen auf der Konsole
    print("Maßstab Tiefe %", round(rechnen_tiefe(d), 3))
    for r in ("x", "y"):
        m, rest = rechnen_seitlich(d, r)
        print(f"seitlich {r}: Maßstab %", round(m, 3), "Rest RMS", round(rest, 4))
    for r, e in rechnen_drehtest(dreh).items():
        print("Drehtest", r, {k: (round(v, 3) if isinstance(v, float) else None) for k, v in e.items() if isinstance(v, float)})


if __name__ == "__main__":
    main()
