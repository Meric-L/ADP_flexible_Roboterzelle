# Projektanweisungen: Messdaten-Auswertung und Abbildungen

## Zweck

Der Ordner `auswertung/` (bis 12.12.2026 ein eigenes Repo) dient der Messdaten-Auswertung und der Erstellung der Abbildungen für die Ausarbeitung (LaTeX, Branch `latex-ausarbeitung`).
Rohdaten liegen außerhalb des Repos, Pfad über `ADP_MESSDATEN` (Standard `~/ADP/messdaten`). Die Übersicht steht in `MESSUNGEN.md` und `NACHMESSEN.md`; je Reihe gibt es ein `README.md`.

## Aufbau je Thema

- Je Thema ein Ordner (Vorbilder: `Rauschen/`, `Reihe10/`).
- Genau diese Kette:
  - `extrahieren_<thema>.py` liest die Rohdaten (JSON/PNG) und schreibt `csv/*.csv` mit genau den Daten, die in den Plots verwendet werden.
  - `plot_<thema>.py` liest **ausschließlich** diese CSV(s) und schreibt `abbildungen/*.pdf`.
  - Kein Plotskript liest Rohdaten.
- Immer eine Quellen-CSV `csv/<thema>_quellen.csv` mit den Spalten Datei (relativ zu `messdaten/`), Bytes und sha256. Damit ist festgehalten, welche Rohdaten genau eingingen.
- Jede Abbildung wird zusätzlich in `auswertung/DATENQUELLEN.md` eingetragen, mit:
  - Rohdatenordner,
  - Versuche bzw. Bilder,
  - Herkunft (Repo/Branch/Commit),
  - Kalibrierung,
  - Detektor/Einstellungen.
- Annahmen gehören in das `README.md` des Themenordners.

## Abbildungen und Stil

- Nur PDF. Keine PNG im Repo. Vorschau-PNGs nur in einem temporären Ordner außerhalb des Repos.
- Einheitlicher Stil ausschließlich über `plotstil.py`:
  - `figur()` erzeugt Abbildungen in Endgröße. Breite = LaTeX-`\textwidth` (418,26 pt); die Abbildung wird in LaTeX 1:1 eingebunden.
  - Schrift XCharter 11 pt wie das Dokument (`fontsize=11pt`).
  - Dezimalkomma über `speichern()`.
- Keine eigenen Schriftgrößen oder Farben in den Plotskripten. Ausnahme: kleine Tick- bzw. Titelgrößen bei vielen Panels.
- Winkel-Einheiten in Abbildungen als Wort: „in Grad“, nicht „°“. In Tabellen (LaTeX) und im Text dagegen „°“.
- Farben nur aus `farben_layer.tex`. Das ist eine Kopie der Farbtabelle der LaTeX-Arbeit `ADP_flexible_Roboterzelle`, Branch `latex-ausarbeitung`, Datei `latex/farben_layer.tex`. Bei Änderungen dort wird `farben_layer.tex` angeglichen.
  - Layer 1 (Deckenkamera) = `LayerEins*`, grün.
  - Layer 2 (Handkamera) = `LayerZwei*`, gelb.
  - Roboter = `Roboter*`.
  - Backend = grau.
  - AchseX* = rot (Messrichtung x), AchseY* = lila (Messrichtung y).
  - Kräftig = Kurven und Punkte.
  - Rand = Marker- und Balkenrand.
  - Pastell = Flächen.

## Tag-Erkennung und Lageschätzung

- Tag-Erkennung und Lageschätzung immer mit dem Code des Systems (`src/tagloc` dieses Repos bzw. die eingefrorene Kopie `systemcode_3165885/`).
- Presets stammen aus `vision_server/server.py`.
- Nicht `pupil_apriltags` verwenden.

## Ablagefehler (Use-Case-Reihen)

- Ablagefehler immer getrennt nach x und y darstellen.
- Darstellung im Blatt-KS (Zielblatt).
- Kennzahlen nach ISO 5725:
  - Richtigkeit = Mittelwert (systematischer Fehler), mit 95-%-Konfidenzintervall.
  - Präzision = Standardabweichung.
  - Genauigkeit = RMS zum Soll.
- Ausnahme Thesis-Tabelle Ablagefehler (`Reihe11/tabellen/ablage.tex`, Entscheidung Meric 21.12.2026): Layer nebeneinander,
  Versatz $\mu_x$/$\mu_y$, AP und RP nach ISO 9283 (Kreis um den Sollpunkt), Treffer im 5-mm-Kreis; kein KI/RMS.
  WF3 erfüllt bei AP + RP ≤ 5 mm, FF9 bei ≤ 10 mm; Pose 4 (Halt vor der Gelenkgrenze) wird nicht gewertet.
  Die Abbildung `ablage.pdf` zeigt weiter x und y getrennt mit KI.

## Git

- Nichts pushen ohne ausdrückliche Freigabe.
- Arbeit in einem Worktree unter `.claude/worktrees/` des Repos `ADP_flexible_Roboterzelle`, danach auf `main` übernehmen.

## Ausführen

```
python3 auswertung/<Thema>/extrahieren_<thema>.py
python3 auswertung/<Thema>/plot_<thema>.py
```

Optionen: `--daten` für den Rohdatenpfad.
