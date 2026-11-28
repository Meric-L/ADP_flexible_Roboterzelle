"""Abbildungen zur Güte der Handkamera-Kalibrierung (Layer 2). Liest nur die CSVs aus csv/
(erzeugt von extrahieren_kalibrierung.py).

  distanzstuecke.pdf   Intrinsik: Schrittfehler (gemessen - Soll) beim Distanzstück-Test, Tiefe und seitlich x/y
  extrinsik.pdf        Extrinsik: Höhe der Distanzstücke in Roboterbasis, gemessen - Soll
  drehtest.pdf         Extrinsik: Drehtest um die optische Achse, Blattmitte in Roboterbasis je Arbeitsabstand

Die Rechenfunktionen (rechnen_*) werden auch von tabelle_kalibrierung.py benutzt.
"""
import csv
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import GRAU, LAYER_FARBE, LAYER_RAND, LAYER_PASTELL, figur, speichern  # noqa: E402

CSV = HIER / "csv"
OUT = HIER / "abbildungen"
H_REF = "19,9"


def lesen(name):
    with open(CSV / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def komma(x, n=2, vorzeichen=False):
    s = f"{x:+.{n}f}" if vorzeichen else f"{x:.{n}f}"
    return s.replace(".", ",").replace("-", "−") if vorzeichen else s.replace(".", ",")


# ---------- Rechnung ----------

def rechnen_tiefe(bilder):
    """Tiefe: Schritte relativ zur Lage 19,9 mm. Gibt Liste (Name, Soll, gemessen) und Maßstabsfehler in %."""
    z = [r for r in bilder if r["reihe"] == "tiefe" and r["verworfen"] == "0"]
    mitte = {}
    for l in ("19,9", "39,8", "59,7"):
        v = [float(r["abstand_mm"]) for r in z if r["lage"] == l]
        mitte[l] = (float(next(r["soll_mm"] for r in z if r["lage"] == l)), np.mean(v), np.std(v, ddof=1), len(v))
    ref = mitte[H_REF]
    schritte = []
    for l in ("39,8", "59,7"):
        soll = mitte[l][0] - ref[0]
        schritte.append((f"{H_REF}→{l}", soll, ref[1] - mitte[l][1]))
    s = np.array([[x[1], x[2]] for x in schritte])
    massstab = (s[:, 0] @ s[:, 1] / (s[:, 0] @ s[:, 0]) - 1) * 100  # Gerade durch den Ursprung (Lage 19,9 = Bezug)
    return schritte, massstab, mitte


def rechnen_seitlich(bilder, reihe):
    """Seitlich: Lagenmittel der Brettposition, Schritte zwischen aufeinanderfolgenden Lagen.
    Maßstabsfehler = Steigung der Geraden (Lagenmittel gegen Soll, freier Achsenabschnitt) - 1, Rest = RMS der Abweichungen."""
    z = [r for r in bilder if r["reihe"] == reihe]
    lagen = []
    for r in z:
        k = (r["lage"], float(r["soll_mm"]))
        if not lagen or lagen[-1]["k"] != k:
            lagen.append(dict(k=k, pos=[], rand=False))
        lagen[-1]["pos"].append(float(r["position_mm"]))
        lagen[-1]["rand"] |= r["randbild"] == "1"
    soll = np.array([l["k"][1] for l in lagen])
    pos = np.array([np.mean(l["pos"]) for l in lagen])
    a, b = np.polyfit(soll, pos, 1)
    rest = pos - (a * soll + b)
    vz = np.sign(a)
    schritte = []
    for u, v, pu, pv in zip(lagen, lagen[1:], pos, pos[1:]):
        if reihe == "y" and v["k"][0] == "Mutter" and u["k"][0] == "59,7":
            continue  # Rückfahrt zur Mutter nur zur Wiederholbarkeit der Mutter-Lage
        schritte.append((f"{u['k'][0]}→{v['k'][0]}", abs(v["k"][1] - u["k"][1]), vz * (pv - pu) * np.sign(v["k"][1] - u["k"][1]),
                         v["rand"]))
    return schritte, (abs(a) - 1) * 100, float(np.sqrt(np.mean(rest ** 2)))


def rechnen_hoehen(hoehen):
    out = []
    for l in ("19,9", "39,8", "59,7"):
        z = [float(r["z_basis_mm"]) for r in hoehen if r["lage"] == l and r["verworfen"] == "0"]
        out.append((l, float(next(r["soll_mm"] for r in hoehen if r["lage"] == l)), np.mean(z), np.std(z, ddof=1)))
    return out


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

def abb_distanzstuecke(bilder):
    tiefe, ms_t, _ = rechnen_tiefe(bilder)
    fig, (a, b) = figur(0.5, ncols=2, width_ratios=[2, 5])
    # (a) Tiefe
    x = np.arange(len(tiefe))
    a.axhline(0, color=GRAU, lw=0.8)
    a.scatter(x, [t[2] - t[1] for t in tiefe], s=36, color=LAYER_FARBE[2], edgecolor=LAYER_RAND[2], linewidth=0.7, zorder=3)
    a.set_xticks(x, [komma(t[1], 1) for t in tiefe])
    a.set_xlabel("Soll-Schritt in mm")
    a.set_xlim(-0.6, len(tiefe) - 0.4)
    a.set_ylabel("gemessen − Soll in mm")
    a.set_title("(a) Tiefe", loc="left", fontsize=10)
    # (b) seitlich
    b.axhline(0, color=GRAU, lw=0.8)
    pos, lab = 0, []
    for reihe, marker in (("x", "o"), ("y", "s")):
        schritte, ms, rest = rechnen_seitlich(bilder, reihe)
        xs = np.arange(len(schritte)) + pos
        for xi, s in zip(xs, schritte):
            rand = s[3]
            b.scatter(xi, s[2] - s[1], s=36, marker=marker, color="white" if rand else LAYER_FARBE[2],
                      edgecolor=LAYER_RAND[2], linewidth=1.2 if rand else 0.7, zorder=3,
                      label=None)
            lab.append(komma(s[1], 2 if round(s[1], 2) % 1 else 1))
            if rand:
                b.annotate("Randbild", (xi, s[2] - s[1]), xytext=(-4, 0), textcoords="offset points", ha="right", va="center", fontsize=9)
        b.text(xs.mean(), 1.0, f"{reihe}-Richtung", transform=b.get_xaxis_transform(), ha="center", va="bottom", fontsize=10)
        pos += len(schritte) + 0.8
    b.set_xticks(np.concatenate([np.arange(3), np.arange(3) + 3.8]), lab)
    b.set_xlabel("Soll-Schritt in mm")
    b.set_xlim(-0.6, 6.4)
    b.set_title("(b) seitlich", loc="left", fontsize=10, pad=14)
    lim = 1.35 * max(abs(np.array(a.get_ylim())).max(), abs(np.array(b.get_ylim())).max())
    a.set_ylim(-lim, lim)
    b.set_ylim(-lim, lim)
    speichern(fig, OUT, "distanzstuecke")
    return fig


def abb_extrinsik(hoehen):
    h = rechnen_hoehen(hoehen)
    fig, ax = figur(0.5, breite_anteil=0.6)
    x = np.arange(len(h))
    ax.axhline(0, color=GRAU, lw=0.8)
    ax.scatter(x, [t[2] - t[1] for t in h], s=36, color=LAYER_FARBE[2], edgecolor=LAYER_RAND[2], linewidth=0.7, zorder=3)
    ax.set_xticks(x, [f"{komma(t[1], 1)}" for t in h])
    ax.set_xlim(-0.6, len(h) - 0.4)
    ax.set_xlabel("Distanzstück in mm (Soll)")
    ax.set_ylabel("z − Soll in mm")
    ax.set_ylim(-1, 1)
    speichern(fig, OUT, "extrinsik")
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
    bilder, hoehen, dreh = lesen("intrinsik_bilder.csv"), lesen("extrinsik_hoehen.csv"), lesen("drehtest_versuche.csv")
    abb_distanzstuecke(bilder)
    abb_extrinsik(hoehen)
    abb_drehtest(dreh)
    # Kennzahlen auf der Konsole
    tiefe, ms, mitte = rechnen_tiefe(bilder)
    print("Tiefe: Schritte", [(s[0], round(s[1], 3), round(s[2], 3)) for s in tiefe], "Maßstab %", round(ms, 3))
    for r in ("x", "y"):
        s, m, rest = rechnen_seitlich(bilder, r)
        print(f"seitlich {r}:", [(a, round(b_, 3), round(c, 3), e) for a, b_, c, e in s], "Maßstab %", round(m, 3), "Rest RMS", round(rest, 4))
    print("Höhen:", [(a, b_, round(c, 3), round(e, 3)) for a, b_, c, e in rechnen_hoehen(hoehen)])
    for r, e in rechnen_drehtest(dreh).items():
        print("Drehtest", r, {k: (round(v, 3) if isinstance(v, float) else None) for k, v in e.items() if isinstance(v, float)})


if __name__ == "__main__":
    main()
