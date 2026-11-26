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
    """Schreibt <name>.pdf (LaTeX) und <name>.png (Vorschau); setzt vorher das Dezimalkomma."""
    ordner = Path(ordner)
    ordner.mkdir(parents=True, exist_ok=True)
    komma_achsen(fig)
    for ext in ("pdf", "png"):
        pfad = ordner / f"{name}.{ext}"
        fig.savefig(pfad)
        print("gespeichert:", pfad)
