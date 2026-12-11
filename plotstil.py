"""Gemeinsamer Plotstil fuer alle Abbildungen der Ausarbeitung.

Schrift XCharter, Groessen passend zu 11 pt, Abbildungen in Endgroesse (1:1 in LaTeX).
Farben kommen aus farben_layer.tex (gleiche Quelle wie in der Ausarbeitung).
"""
import re
import warnings
from pathlib import Path

import matplotlib
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, LogFormatter, NullFormatter, ScalarFormatter

WURZEL = Path(__file__).resolve().parent
TEXTBREITE_IN = 418.25555 / 72.27  # LaTeX \textwidth in Zoll

SCHRIFT_ORDNER = Path("/usr/share/texlive/texmf-dist/fonts/opentype/public/xcharter")
SCHRIFTEN = ["XCharter-Roman.otf", "XCharter-Bold.otf", "XCharter-Italic.otf", "XCharter-BoldItalic.otf"]


def _farben_lesen(pfad):
    muster = re.compile(r"\\definecolor\{(\w+)\}\{HTML\}\{([0-9A-Fa-f]{6})\}")
    return {n: "#" + h.lower() for n, h in muster.findall(pfad.read_text(encoding="utf-8"))}


FARBEN = _farben_lesen(WURZEL / "farben_layer.tex")
LAYER_FARBE = {1: FARBEN["LayerEinsKraeftig"], 2: FARBEN["LayerZweiKraeftig"]}
LAYER_RAND = {1: FARBEN["LayerEinsRand"], 2: FARBEN["LayerZweiRand"]}
LAYER_PASTELL = {1: FARBEN["LayerEinsPastell"], 2: FARBEN["LayerZweiPastell"]}
LAYER_NAME = {1: "Layer 1 (Deckenkamera)", 2: "Layer 2 (Handkamera)"}
GRAU = "#666666"
# Kräftig/Rand je Komponente (Frontend blau, Roboter orange, Backend grau)
KOMP_FARBE = {k: FARBEN[k + "Kraeftig"] for k in ("Frontend", "Roboter", "Orange", "Backend", "AchseX", "AchseY")}
KOMP_RAND = {k: FARBEN[k + "Rand"] for k in ("Frontend", "Roboter", "Orange", "Backend", "AchseX", "AchseY")}


def _schrift_laden():
    fehlt = [s for s in SCHRIFTEN if not (SCHRIFT_ORDNER / s).exists()]
    if fehlt:
        warnings.warn("XCharter nicht gefunden, nutze Serifenschrift: " + ", ".join(fehlt))
        return False
    for s in SCHRIFTEN:
        fm.fontManager.addfont(str(SCHRIFT_ORDNER / s))
    return True


def _stil_setzen():
    rc = matplotlib.rcParams
    if _schrift_laden():
        rc["font.family"] = "XCharter"
        rc["mathtext.fontset"] = "custom"
        rc["mathtext.rm"] = "XCharter"
        rc["mathtext.it"] = "XCharter:italic"
        rc["mathtext.bf"] = "XCharter:bold"
    else:
        rc["font.family"] = "serif"
    rc["font.size"] = 10
    rc["axes.labelsize"] = 11
    rc["axes.titlesize"] = 11
    rc["xtick.labelsize"] = 10
    rc["ytick.labelsize"] = 10
    rc["legend.fontsize"] = 10
    rc["legend.frameon"] = False
    rc["axes.spines.top"] = False
    rc["axes.spines.right"] = False
    rc["axes.grid"] = True
    rc["grid.color"] = "#E3E3E3"
    rc["grid.linewidth"] = 0.6
    rc["axes.axisbelow"] = True
    rc["axes.unicode_minus"] = False
    rc["pdf.fonttype"] = 42
    rc["savefig.dpi"] = 300
    rc["savefig.bbox"] = "standard"
    rc["figure.constrained_layout.w_pad"] = 0.04
    rc["figure.constrained_layout.h_pad"] = 0.04


_stil_setzen()


def figur(hoehe_anteil=0.6, ncols=1, nrows=1, breite_anteil=1.0, **kw):
    """Figur in Endgroesse: Breite = breite_anteil * Textbreite, Hoehe = hoehe_anteil * Breite."""
    b = breite_anteil * TEXTBREITE_IN
    return plt.subplots(nrows, ncols, figsize=(b, hoehe_anteil * b), layout="constrained", **kw)


def _dezimal_komma(v, _pos=None):
    return f"{v:.10g}".replace(".", ",")


def komma_achsen(fig_oder_ax):
    """Dezimalkomma an allen Achsen (auch Log-Achsen: 0,01 / 0,1 / 1 statt 10^-1)."""
    achsen = fig_oder_ax.axes if hasattr(fig_oder_ax, "axes") else [fig_oder_ax]
    for ax in achsen:
        for a in (ax.xaxis, ax.yaxis):
            if not isinstance(a.get_major_formatter(), (ScalarFormatter, LogFormatter)):
                continue  # Kategorie-Beschriftungen unveraendert lassen
            a.set_major_formatter(FuncFormatter(_dezimal_komma))
            if a.get_scale() == "log":
                a.set_minor_formatter(NullFormatter())


def speichern(fig, ordner, name):
    """Schreibt <name>.pdf (LaTeX); setzt vorher das Dezimalkomma."""
    ordner = Path(ordner)
    ordner.mkdir(parents=True, exist_ok=True)
    komma_achsen(fig)
    pfad = ordner / f"{name}.pdf"
    fig.savefig(pfad)
    print("gespeichert:", pfad)


def ellipse_2sigma(dx, dy, n=100):
    """2σ-Ellipse aus der Stichprobenkovarianz (ddof=1): Halbachsen 2*sqrt(Eigenwerte)."""
    import numpy as np
    ew, ev = np.linalg.eigh(np.cov(dx, dy, ddof=1))
    t = np.linspace(0, 2 * np.pi, n)
    p = ev @ (2 * np.sqrt(ew)[:, None] * np.array([np.cos(t), np.sin(t)]))
    return p[0], p[1]


# t-Quantil 0,975 fuer 1..30 Freiheitsgrade (Rueckfall, falls scipy fehlt)
_T975 = [12.7062, 4.3027, 3.1824, 2.7764, 2.5706, 2.4469, 2.3646, 2.3060, 2.2622, 2.2281,
         2.2010, 2.1788, 2.1604, 2.1448, 2.1314, 2.1199, 2.1098, 2.1009, 2.0930, 2.0860,
         2.0796, 2.0739, 2.0687, 2.0639, 2.0595, 2.0555, 2.0518, 2.0484, 2.0452, 2.0423]


def t95(n):
    """t-Quantil 0,975 mit n-1 Freiheitsgraden (zweiseitiges 95-%-Intervall)."""
    df = n - 1
    try:
        from scipy.stats import t
        return float(t.ppf(0.975, df))
    except ImportError:
        if 1 <= df <= 30:
            return _T975[df - 1]
        return 1.96
