"""Abbildungen zur Güte der Handkamera-Kalibrierung (Layer 2). Liest nur die CSVs aus csv/
(erzeugt von extrahieren_kalibrierung.py).

  distanzstuecke.pdf   Distanzstück-Test, gemessen - Soll: (a) Tiefe, (b) seitlich x/y (Intrinsik), (c) Höhe in Roboterbasis (Extrinsik)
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
    Rest = RMS der Abweichungen zur Geraden (mm). Alle Lagen der Serie, auch die wiederholte Anschlag-Lage."""
    z = _zeilen(d, "seitlich", serie)
    soll = np.array([float(r["soll_mm"]) for r in z])
    gem = np.array([float(r["gemessen_mm"]) for r in z])
    a, b = np.polyfit(soll, gem, 1)
    return (a - 1) * 100, float(np.sqrt(np.mean((gem - (a * soll + b)) ** 2)))


def kreis(p):
    """Algebraische Kreisanpassung (Kåsa): Mittelpunkt, Radius, RMS der Radialabweichung."""
    A = np.c_[2 * p, np.ones(len(p))]
    s = np.linalg.lstsq(A, (p ** 2).sum(1), rcond=None)[0]
    c = s[:2]
    r = float(np.sqrt(s[2] + c @ c))
    return c, r, float(np.sqrt(np.mean((np.linalg.norm(p - c, axis=1) - r) ** 2)))


def rechnen_drehtest(dreh):
    """Je Reihe: Abweichung der Blattmitte vom Mittel in der Ebene senkrecht zur optischen Achse (Kamera-x/y des Referenzzustands,
    in Roboterbasis), Kreisanpassung, Kippen der Blattnormale (Kreisradius der Normalenprojektion in Grad)."""
    out = {}
    for reihe in sorted({r["reihe"] for r in dreh}):
        z = [r for r in dreh if r["reihe"] == reihe]
        g = lambda *n: np.array([[float(r[k]) for k in n] for r in z])
        P = g("blattmitte_x_mm", "blattmitte_y_mm", "blattmitte_z_mm")
        N = g("normale_x", "normale_y", "normale_z")
        u, v, w = g("ref_ux", "ref_uy", "ref_uz")[0], g("ref_vx", "ref_vy", "ref_vz")[0], g("ref_wx", "ref_wy", "ref_wz")[0]
        d = P - P.mean(0)
        uv = np.c_[d @ u, d @ v]
        c, r, rms = kreis(uv)
        cn, rn, rmsn = kreis(np.c_[N @ u, N @ v])
        out[reihe] = dict(winkel=g("winkel_deg")[:, 0], uv=uv, axial=d @ w, c=c, r=r, rms_kreis=rms,
                          streuung=float(np.sqrt(np.mean(np.sum(uv ** 2, axis=1)))),
                          kipp=float(np.degrees(np.arcsin(rn))), kipp_rms=float(np.degrees(rmsn)),
                          hoehe=float(g("hoehe_mm").mean()), abstand=float(g("abstand_z_mm").mean()), n=len(z))
    return out


# ---------- Abbildungen ----------

def abb_distanzstuecke(d):
    fig, axs = figur(0.36, ncols=3, sharey=True)
    titel = ("(a) Tiefe, relativ", "(b) Seitlich, relativ", "(c) Höhe über Roboterbasis")
    for ax, t in zip(axs, titel):
        ax.axhline(0, color=GRAU, lw=0.8)
        ax.set_title(t, fontsize=9)
        ax.set_xlabel("Lage des Distanzstücks in mm", fontsize=8)
    farben = {"tiefe": (LAYER_FARBE[2], LAYER_RAND[2]),
              "x": (KOMP_FARBE["Frontend"], KOMP_RAND["Frontend"]),
              "y": (KOMP_FARBE["Roboter"], KOMP_RAND["Roboter"]),
              "z": (KOMP_FARBE["Backend"], KOMP_RAND["Backend"])}
    for ax, panel, serien in ((axs[0], "tiefe", (("tiefe", "o", None),)),
                              (axs[1], "seitlich", (("x", "o", "x"), ("y", "s", "y"))),
                              (axs[2], "hoehe", (("z", "o", None),))):
        for serie, marker, label in serien:
            z = _zeilen(d, panel, serie)
            ax.scatter([float(r["lage_soll_mm"]) for r in z], [float(r["abweichung_mm"]) for r in z], marker=marker, label=label,
                       s=30, color=farben[serie][0], edgecolor=farben[serie][1], linewidth=0.7, zorder=3)
        xs = sorted({float(r["lage_soll_mm"]) for r in _zeilen(d, panel)})
        ax.set_xticks(xs)
        ax.tick_params(labelsize=9)
        ax.set_xlim(min(xs) - 8, max(xs) + 8)
    axs[1].legend(loc="upper left", fontsize=9, handletextpad=0.2, borderpad=0.3)
    axs[0].set_ylabel("gemessen − Soll in mm")
    speichern(fig, OUT, "distanzstuecke")
    return fig


def abb_drehtest(dreh):
    d = rechnen_drehtest(dreh)
    reihen = sorted(d, key=lambda r: d[r]["hoehe"])
    fig, axs = figur(0.52, ncols=len(reihen), sharex=True, sharey=True)
    lim = max(np.abs(d[r]["uv"]).max() for r in reihen) * 1.25
    t = np.linspace(0, 2 * np.pi, 200)
    for ax, r in zip(axs, reihen):
        e = d[r]
        ax.axhline(0, color=GRAU, lw=0.5)
        ax.axvline(0, color=GRAU, lw=0.5)
        ax.plot(e["c"][0] + e["r"] * np.cos(t), e["c"][1] + e["r"] * np.sin(t), color=LAYER_RAND[2], ls="--", lw=1.0, zorder=2)
        ax.plot(*e["uv"].T, color=LAYER_PASTELL[2], lw=0.8, zorder=2)
        ax.scatter(*e["uv"].T, s=16, color=LAYER_FARBE[2], edgecolor=LAYER_RAND[2], linewidth=0.5, zorder=3)
        ax.scatter(*e["uv"][0], s=34, marker="D", color=LAYER_FARBE[2], edgecolor="black", linewidth=0.8, zorder=4)
        ax.set_title(f"{komma(e['hoehe'], 0)} mm, Radius {komma(e['r'], 1)} mm", fontsize=10)
        ax.set_aspect("equal")
        ax.set_xlabel("quer 1 in mm")
    axs[0].set_ylabel("quer 2 in mm")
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
