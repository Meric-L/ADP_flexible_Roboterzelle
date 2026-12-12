"""Abbildungen zu Kamerapose (Layer 1), Modulposition (Layer 1) und Tagpose (Layer 2).
Liest nur die CSVs aus csv/ (erzeugt von extrahieren_positionsrauschen.py)."""
import csv
import sys
from pathlib import Path

import cv2
import matplotlib.pyplot as plt
import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from plotstil import (GRAU, LAYER_FARBE, LAYER_RAND, TEXTBREITE_IN, ellipse_2sigma, figur,  # noqa: E402
                      speichern)

CSV = HIER / "csv"
OUT = HIER / "abbildungen"
EINZEL_MARKER = {"583": "s", "584": "^", "585": "D", "586": "v"}
EINZEL_GRAU = {"583": "#8a8a8a", "584": "#b0b0b0", "585": "#6c6c6c", "586": "#c8c8c8"}


def komma(x, n=2):
    return f"{x:.{n}f}".replace(".", ",")


def zwei_stellen(v):
    """Zwei signifikante Stellen mit Dezimalkomma."""
    if v == 0:
        return "0"
    nachkomma = max(0, 1 - int(np.floor(np.log10(abs(v)))))
    return komma(float(f"{v:.2g}"), nachkomma)


def lesen(pfad):
    with open(pfad, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def spalten(zeilen, *namen):
    return np.array([[float(r[n]) for n in namen] for r in zeilen])


# ---------- Rotationen ----------

def quat_matrix(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def rot_abweichungen(R, lokal):
    """Abweichungsvektoren (Grad, n x 3) jeder Rotation vom Mittel.
    lokal=False: Weltrahmen, rotvec(R_i R_m^T); lokal=True: Rahmen des Objekts, rotvec(R_m^T R_i)."""
    qs = np.array([_quat(r) for r in R])
    ew, ev = np.linalg.eigh(qs.T @ qs)
    Rm = quat_matrix(ev[:, -1])
    d = []
    for r in R:
        rel = Rm.T @ r if lokal else r @ Rm.T
        d.append(np.degrees(cv2.Rodrigues(rel)[0].ravel()))
    return np.array(d)


def _quat(R):
    from math import copysign, sqrt
    q = np.empty(4)
    q[0] = sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    q[1] = copysign(sqrt(max(0.0, 1 + R[0, 0] - R[1, 1] - R[2, 2])) / 2, R[2, 1] - R[1, 2])
    q[2] = copysign(sqrt(max(0.0, 1 - R[0, 0] + R[1, 1] - R[2, 2])) / 2, R[0, 2] - R[2, 0])
    q[3] = copysign(sqrt(max(0.0, 1 - R[0, 0] - R[1, 1] + R[2, 2])) / 2, R[1, 0] - R[0, 1])
    return q


def rotationen(zeilen):
    return [quat_matrix([float(r[k]) for k in ("q_w", "q_x", "q_y", "q_z")]) for r in zeilen]


def sigma_kipp_gier(d):
    """Kippen = Drehung um die beiden Achsen senkrecht zur z-Achse (je Achse vergleichbar mit 1D-σ), Gieren = um z."""
    n = len(d)
    return np.sqrt((d[:, :2] ** 2).sum() / (2 * (n - 1))), d[:, 2].std(ddof=1)


# ---------- gemeinsame Streupanel ----------

def streupanel(ax, dx, dy, lim, farbe, rand):
    ax.scatter(dx, dy, s=10, color=farbe, edgecolor=rand, linewidth=0.5, zorder=3)
    ax.plot(*ellipse_2sigma(dx, dy), color=rand, ls="--", lw=1.0)
    ax.axhline(0, color=GRAU, lw=0.5)
    ax.axvline(0, color=GRAU, lw=0.5)
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal", adjustable="box")
    ax.locator_params(nbins=3)


def grenze(*felder):
    """Symmetrische Achsengrenze: 1,3 x groesste Abweichung samt 2σ-Ellipse."""
    m = 0.0
    for dx, dy in felder:
        m = max(m, np.abs(np.concatenate([dx, dy, *ellipse_2sigma(dx, dy)])).max())
    return 1.3 * m


# ---------- P1: Kamerapose Layer 1 ----------

def kamerapose(zeilen):
    verfahren = ["gemeinsam"] + [f"einzeln_{t}" for t in ("583", "584", "585", "586")]
    erg = {}
    print("\n== P1: Kamerapose Layer 1 (je Einzelbild, Weltrahmen) ==")
    print("verfahren      n  sx_mm   sy_mm   sz_mm   s_kipp_deg s_gier_deg  reproj_px  n_welttags")
    for v in verfahren:
        z = [r for r in zeilen if r["verfahren"] == v]
        p = spalten(z, "x_mm", "y_mm", "z_mm")
        d = rot_abweichungen(rotationen(z), lokal=False)
        sk, sg = sigma_kipp_gier(d)
        erg[v] = dict(d=p - p.mean(axis=0), s=p.std(axis=0, ddof=1), kipp=sk, gier=sg, n=len(z))
        rp = np.mean([float(r["reproj_px"]) for r in z])
        print(f"{v:12s} {len(z):3d} {erg[v]['s'][0]:7.3f} {erg[v]['s'][1]:7.3f} {erg[v]['s'][2]:7.3f} "
              f"{sk:10.4f} {sg:10.4f} {rp:10.3f}  {z[0]['n_welttags']}")

    b = TEXTBREITE_IN
    fig = plt.figure(figsize=(b, 0.62 * b), layout="constrained")
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.25])
    a = fig.add_subplot(gs[:, 0])
    bp = fig.add_subplot(gs[0, 1])
    br = fig.add_subplot(gs[1, 1])
    lim = grenze(*[(e["d"][:, 0], e["d"][:, 1]) for e in erg.values()]) / 1.3
    for v in verfahren[1:]:
        t = v.split("_")[1]
        a.scatter(erg[v]["d"][:, 0], erg[v]["d"][:, 1], s=14, marker=EINZEL_MARKER[t], color=EINZEL_GRAU[t],
                  edgecolor="#555555", linewidth=0.4, zorder=3, label=f"Tag {t} allein")
    a.scatter(erg["gemeinsam"]["d"][:, 0], erg["gemeinsam"]["d"][:, 1], s=14, color=LAYER_FARBE[1],
              edgecolor=LAYER_RAND[1], linewidth=0.5, zorder=4, label="gemeinsam")
    a.axhline(0, color=GRAU, lw=0.5)
    a.axvline(0, color=GRAU, lw=0.5)
    a.set_xlim(-1.15 * lim, 1.15 * lim)
    a.set_ylim(-1.15 * lim, 1.15 * lim)
    a.set_aspect("equal", adjustable="box")
    a.locator_params(nbins=4)
    a.set_xlabel("Δx in mm")
    a.set_ylabel("Δy in mm")
    a.set_title("(a) Kameraposition, Draufsicht", fontsize=10)
    a.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncols=2, fontsize=9, handletextpad=0.2,
             columnspacing=0.8)

    namen = ["gemeinsam"] + [t for t in ("583", "584", "585", "586")]
    farben = [LAYER_FARBE[1]] + [EINZEL_GRAU[t] for t in namen[1:]]
    ränder = [LAYER_RAND[1]] + ["#555555"] * 4
    x = np.arange(len(namen))
    for i, (v, c, rd) in enumerate(zip(verfahren, farben, ränder)):
        e = erg[v]
        sxy = np.sqrt((e["s"][0] ** 2 + e["s"][1] ** 2) / 2)
        for ax, (w1, w2) in ((bp, (sxy, e["s"][2])), (br, (e["kipp"], e["gier"]))):
            ax.bar(i - 0.2, w1, 0.38, color=c, edgecolor=rd, linewidth=0.8, zorder=3)
            ax.bar(i + 0.2, w2, 0.38, color=c, edgecolor=rd, linewidth=0.8, hatch="////", zorder=3)
    for ax, titel, einheit in ((bp, "(b) σ Position", "mm"), (br, "(c) σ Drehung", "Grad")):
        ax.set_xticks(x, ["gem."] + namen[1:], fontsize=10)
        ax.set_title(titel, fontsize=10)
        ax.set_ylabel(f"σ in {einheit}")
        ax.grid(axis="x", visible=False)
        ax.set_yscale("log")
        ax.set_ylim(top=ax.get_ylim()[1] * 5)
    br.set_xlabel("Welt-Tag (gem. = alle vier)", fontsize=10)
    from matplotlib.patches import Patch
    bp.legend(handles=[Patch(facecolor="white", edgecolor=GRAU, label="x/y"),
                       Patch(facecolor="white", edgecolor=GRAU, hatch="////", label="z")],
              loc="upper right", ncols=2, fontsize=9, handlelength=1.2)
    br.legend(handles=[Patch(facecolor="white", edgecolor=GRAU, label="Kippen"),
                       Patch(facecolor="white", edgecolor=GRAU, hatch="////", label="Gieren")],
              loc="upper right", ncols=2, fontsize=9, handlelength=1.2)
    speichern(fig, OUT, "kamerapose_layer1")
    return erg


# ---------- P2: Modulposition Layer 1 ----------

def winkel_abw(w):
    """Abweichung vom zirkulaeren Mittel, in (-180, 180]."""
    r = np.radians(w)
    m = np.arctan2(np.sin(r).mean(), np.cos(r).mean())
    return np.degrees(np.angle(np.exp(1j * (r - m))))


def modulposition(zeilen):
    print("\n== P2: Modulposition Layer 1 (Weltrahmen, mm / Grad) ==")
    print("tag verfahren     n  mean_x   mean_y   mean_z  sx_mm  sy_mm  sz_mm  s_yaw_deg  h_mm")
    tags = ("1", "3")
    verf = (("voll3d", "volle 3D-Lage"), ("strahl_hoehe", "Strahl auf Höhe h"))
    daten = {}
    for t in tags:
        for v, _ in verf:
            z = [r for r in zeilen if r["tag_id"] == t and r["verfahren"] == v]
            p = spalten(z, "x_mm", "y_mm", "z_mm")
            yaw = winkel_abw(spalten(z, "yaw_deg")[:, 0])
            h = float(z[0]["hoehe_h_mm"])
            daten[(t, v)] = dict(d=p - p.mean(axis=0), s=p.std(axis=0, ddof=1), yaw=yaw.std(ddof=1), h=h)
            m = p.mean(axis=0)
            s = daten[(t, v)]["s"]
            print(f"{t:>3} {v:12s} {len(z):3d} {m[0]:8.1f} {m[1]:8.1f} {m[2]:8.1f} {s[0]:6.3f} {s[1]:6.3f} {s[2]:6.3f} "
                  f"{daten[(t, v)]['yaw']:9.4f} {h:6.0f}")

    b = TEXTBREITE_IN
    fig, axs = plt.subplots(2, 2, figsize=(b, 0.84 * b), layout="constrained")
    for i, t in enumerate(tags):
        lim = grenze(*[(daten[(t, v)]["d"][:, 0], daten[(t, v)]["d"][:, 1]) for v, _ in verf])
        for j, (v, name) in enumerate(verf):
            ax = axs[i, j]
            e = daten[(t, v)]
            streupanel(ax, e["d"][:, 0], e["d"][:, 1], lim, LAYER_FARBE[1], LAYER_RAND[1])
            ax.set_title(f"Tag {t}, {name}", fontsize=10)
            ax.set_xlabel("Δx in mm")
            if j == 0:
                ax.set_ylabel("Δy in mm")
    speichern(fig, OUT, "modulposition_layer1")
    return daten


# ---------- P3: Tagpose Layer 2 ----------

def quer_entlang(p, R_zeilen):
    """Zerlegt die Abweichungen p (n x 3, mm, Kamerarahmen) in zwei Querachsen (u, v) und entlang des Strahls.
    u: Bild-x-Richtung senkrecht zum Strahl, v = r x u. sigma_quer wie in plot_rauschen.zerlegung."""
    n = len(p)
    m = p.mean(axis=0)
    r = m / np.linalg.norm(m)
    u = np.array([1.0, 0, 0]) - r[0] * r
    u /= np.linalg.norm(u)
    v = np.cross(r, u)
    d = p - m
    qu, qv, l = d @ u, d @ v, d @ r
    quer = np.sqrt((qu ** 2 + qv ** 2).sum() / (2 * (n - 1)))
    return qu, qv, quer, l.std(ddof=1), np.linalg.norm(m)


def ellipse_kopplung(p, z):
    """Querstreuung der Tagmitte (Ebene senkrecht zum Strahl): Achsverhaeltnis der Ellipse und |r| zwischen der
    Abweichung entlang ihrer Hauptachse und der Kippung der Tag-Normale (Komponente in der Querebene, je Achse;
    der groessere Wert). Zeigt, ob die lange Achse aus der Kopplung von Querlage und Neigung des Tags stammt."""
    qu, qv, _, _, _ = quer_entlang(p, z)
    m = p.mean(axis=0)
    r = m / np.linalg.norm(m)
    u = np.array([1.0, 0, 0]) - r[0] * r
    u /= np.linalg.norm(u)
    v = np.cross(r, u)
    q = np.c_[qu, qv]
    ew, ev = np.linalg.eigh(np.cov(q.T))
    haupt = q @ ev[:, 1]
    n = np.array([R[:, 2] for R in rotationen(z)])  # Tag-Normale im Kamerarahmen
    dn = n - n.mean(axis=0)
    rk = max(abs(np.corrcoef(haupt, dn @ u)[0, 1]), abs(np.corrcoef(haupt, dn @ v)[0, 1]))
    return np.sqrt(ew[1] / ew[0]), rk


def tagpose_layer2(zeilen):
    serien = [("LV2_Messrauschen/lauf_003", "2"),
              ("LV2_Messrauschen/lauf_005", "583"), ("LV2_Messrauschen/lauf_006", "584"),
              ("LV2_Messrauschen/lauf_007", "585"), ("LV2_Messrauschen/lauf_008", "586")]
    print("\n== P3: Tagpose Layer 2 (Kamerarahmen, mm / Grad) ==")
    print("serie  tag  n  dist_mm  quer_mm  entl_mm  s_kipp_deg s_gier_deg  reproj_px  px/mm  achsverh  r_kipp")
    erg = []
    for serie, tag in serien:
        z = [r for r in zeilen if r["serie"] == serie and r["tag_id"] == tag]
        p = spalten(z, "x_mm", "y_mm", "z_mm")
        qu, qv, quer, ent, dist = quer_entlang(p, z)
        d = rot_abweichungen(rotationen(z), lokal=True)
        sk, sg = sigma_kipp_gier(d)
        rp = np.mean([float(r["reproj_px"]) for r in z])
        pxmm = np.mean([float(r["px_pro_mm"]) for r in z])
        lauf = serie[-3:]
        av, rk = ellipse_kopplung(p, z)
        print(f"{lauf}  {tag:>4} {len(z):3d} {dist:8.1f} {quer:8.4f} {ent:8.4f} {sk:10.4f} {sg:10.4f} {rp:10.3f} {pxmm:6.3f}"
              f"  {av:8.1f}  {rk:6.2f}")
        erg.append(dict(lauf=lauf, tag=tag, n=len(z), u=qu, v=qv, quer=quer, ent=ent, dist=dist, kipp=sk, gier=sg))

    b = TEXTBREITE_IN
    fig, axs = plt.subplots(2, 3, figsize=(b, 0.68 * b), layout="constrained")
    axs.ravel()[-1].set_visible(False)  # 5 Panels in 3 + 2
    for ax, e in zip(axs.ravel(), erg):
        f, einheit = 1000.0, "µm"  # alle Panels einheitlich in µm (Wunsch Meric, 29.11.2026)
        u, v = e["u"] * f, e["v"] * f
        lim = grenze((u, v))
        streupanel(ax, u, v, lim, LAYER_FARBE[2], LAYER_RAND[2])
        gr = f"{80 if e['tag'] == '2' else 200} mm, {komma(e['dist'] / 1000, 2)} m"
        ax.set_title(f"Tag {e['tag']}\n{gr}", fontsize=10, linespacing=1.15)
        ax.set_xlabel(f"Δu in {einheit}")
        ax.set_ylabel(f"Δv in {einheit}")
    speichern(fig, OUT, "tagpose_layer2")
    return erg


def main():
    # nur Betriebszustand (ecken == pixel); der Subpixel-Vergleich geht nur in die Tabellen
    kam = [r for r in lesen(CSV / "kamerapose_layer1.csv") if r["ecken"] == "pixel"]
    mod = [r for r in lesen(CSV / "modulposition_layer1.csv") if r["ecken"] == "pixel"]
    l2 = lesen(CSV / "tagpose_layer2.csv")
    kamerapose(kam)
    modulposition(mod)
    tagpose_layer2(l2)


if __name__ == "__main__":
    main()
