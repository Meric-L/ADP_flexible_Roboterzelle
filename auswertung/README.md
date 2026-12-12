# Auswertung

Skripte, CSVs, Abbildungen und Tabellen zu allen Versuchen der Ausarbeitung (Kap. 6 und Anhang auf dem
Branch `latex-ausarbeitung`). Bis 12.12.2026 war das ein eigenes Repo
(`ADP_Lokalisierung_Messdaten-_und_Auswertungsscripte`); es wurde mit seiner Historie hierher übernommen.

## Ablauf

Jeder Versuch hat einen eigenen Ordner und dieselbe Kette (Regeln in `DATENQUELLEN.md` und `.claude/CLAUDE.md`):

1. `extrahieren_*.py` liest die Rohdaten und schreibt `csv/`.
2. `plot_*.py` / `tabelle_*.py` lesen nur `csv/` und schreiben `abbildungen/*.pdf` bzw. `tabellen/*.tex`.
3. Die Thesis bindet Kopien davon ein (`latex/Bilder/Kapt6/`, `latex/Tabellen/Kapt6/`); jede Stelle trägt einen
   `%`-Kommentar mit Skript und CSV.

Die Rohdaten (ca. 3,7 GB) liegen **nicht** im Repo. Pfad über die Umgebungsvariable `ADP_MESSDATEN`
(Standard `~/ADP/messdaten`) oder `--daten`. Plots brauchen nur die eingecheckten CSVs.

```bash
# aus dem Repo-Wurzelverzeichnis, mit der Projekt-venv
.venv/bin/python auswertung/Reihe11/extrahieren_reihe11.py   # Rohdaten -> csv/
.venv/bin/python auswertung/Reihe11/plot_ablage.py           # csv/ -> abbildungen/, tabellen/
```

Gemeinsam genutzt: `plotstil.py` (Schrift, Textbreite, Farben aus `farben_layer.tex`, `figur()`, `speichern()`).

## Ordner und Thesis-Bezug

| Ordner | Versuch | Thesis (Kap. 6 / Anhang) | Skripte |
|---|---|---|---|
| `Rauschen/` | Messrauschen Decken- und Handkamera, ruhende Szene | Abb. Kamerapose Decke, Modulposition Decke, Tagpose Hand; Tab. systematische Befunde; Tab. Subpixel (Kap. 7) | `extrahieren_positionsrauschen.py`, `plot_positionsrauschen.py`, `tabelle_positionsrauschen.py` (Bildrauschen: `*_rauschen.py`) |
| `Roboter/` | Wiederholgenauigkeit, Rückkehr, Kinematik-Test | Abb. Wiederholgenauigkeit; Tab. Roboter-Kennwerte | `extrahieren_roboter.py`, `plot_roboter.py`, `tabelle_roboter.py`; Kinematik: `*_kinematik.py` |
| `Kalibrierung/` | Intrinsik und Hand-Auge (Distanzstück-, Seiten-, Dreh-, Höhentest) | Abb. Distanzstücke, Drehtest; Tab. Kennwerte der Kalibrierung | `extrahieren_kalibrierung.py`, `plot_kalibrierung.py`, `tabelle_kalibrierung.py` |
| `Kalibrierung/handeye_offline_cv4/` | Offline-Auswertung der Hand-Auge-Rohdaten (09./10.11.), Drift, Intrinsik 1080p, Kinematik-Experiment | Hintergrund zur Hand-Auge-Kalibrierung | eigene `requirements.txt`; Berichte in `Kalibrierung/handeye_berichte/` |
| `Reihe11/` | Anwendungsfall (Ende-zu-Ende-Referenz): Ablage Layer 1 gegen Layer 2 | Abb. Raumskizze, Ablage, Zerlegung; Tab. Ablagefehler; Anhang: Modullage, Drehung | `extrahieren_reihe11.py`, `extrahieren_zerlegung.py`, `auswerten_r95.py`, `plot_ablage.py`, `plot_zerlegung.py` |
| `Reihe10/` | ältere Use-Case-Reihe (180°-Test) | nicht mehr in der Thesis | `extrahieren_reihe10.py`, `plot_reihe10.py` |
| `Tagablage/` | Ablage direkt auf Tag 3 | Werte im Text (Ursachen des Ablagefehlers) | `extrahieren_tagablage.py` |
| `Absolutgenauigkeit/` | absolute Modullage gegen Lasermessung | Tab. absolute Lage von Tag 3 | `extrahieren_absolutgenauigkeit.py`, `tabelle_absolutgenauigkeit.py` |
| `Lichttest/` | Einfluss der Beleuchtung | Abschnitt Robustheit | `lichttest_auswertung.py` |

Weitere Dateien: `ABBILDUNGEN.md` (jede Thesis-Abbildung und -Tabelle mit Label, Skript und CSV), `DATENQUELLEN.md`
(welche Rohdaten in welche Abbildung eingehen), `OFFENE_FRAGEN.md`.
`Rauschen/systemcode_3165885/` und `Kalibrierung/systemcode_3165885/` sind eingefrorene Kopien des Systemcodes
(Commit `3165885`), damit die Auswertung mit genau dem Detektor des Messzeitpunkts läuft.
