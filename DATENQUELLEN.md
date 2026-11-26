# Datenquellen der Abbildungen

Für jede Abbildung der Ausarbeitung: welche Rohdaten, woher sie stammen und mit welchen Einstellungen sie ausgewertet wurden.
Wird bei jedem neuen Plot ergänzt.

- Rohdatenpfade sind relativ zu `~/ADP/messdaten` (Option `--daten` der Extraktionsskripte).
- Jede Zeile einer CSV trägt in der Spalte `serie` den Ordner, aus dem sie stammt.
- Kette je Thema: Rohdaten → `extrahieren_*.py` → `csv/*.csv` → `plot_*.py` → `abbildungen/*.pdf`.

## Rauschen (Stand 26.11.2026)

Skripte: `Rauschen/extrahieren_rauschen.py` → `Rauschen/csv/rauschen_pixel.csv`, `Rauschen/csv/rauschen_position.csv` → `Rauschen/plot_rauschen.py`.

| Abbildung | Layer | Rohdatenordner | Herkunft | Inhalt |
|---|---|---|---|---|
| `positionsrauschen_layer1.pdf` | 1 | `03_messkette/LV1_Messrauschen/lauf_001` | Repo `ADP_flexible_Roboterzelle`, Branch `messdaten-layer1-rauschen`, Commit `37b1b70` (5 ZIPs in `data/messdaten/layer1_rauschen_20261126`) | 25 verlustfreie Vollbilder 4056×3040 (`SaveRawImage`), 26.11.2026 11:34–11:36, alle 5 s, statische Szene. Tags 1, 3 (80 mm), 583–586 (200 mm). Darstellung: je Tag Ellipsen-Panel (Δx, Δy, 2σ-Ellipse, projizierte Blickrichtung) mit σ quer/entlang der Blickrichtung (Strahl Kamera–Tagmitte). |
| `positionsrauschen_layer2.pdf` | 2 | `01_roboter_wiederholgenauigkeit/rohdaten/2026-11-13_164736_rauschen ein Tag_ wichtig/02_rauschen` | Repo `ADP_flexible_Roboterzelle`, Branch `roboter-wiederholgenauigkeit`, Commit `ed547e9` | 50 Bilder 1920×1080 mit JSON, 13.11.2026 16:47–16:55. Tag 2 (80 mm), 5 Roboterstellungen × 10 Standbilder (`stellung_1` = r_001–010 … `stellung_5` = r_041–050), Abstand ≈ 0,31 m. **Vorläufig, wird ersetzt:** Die stationäre Rauschmessung der Handkamera (ein Tag, eine Stellung, 30 Bilder) wird am 27.11.2026 neu aufgenommen; diese Serie dient nur als Platzhalter. |
| `positionsrauschen_vergleich.pdf` | 1 und 2 | beide oben | wie oben | Zusammenfassung beider Layer. |
| `bildrauschen.pdf` | 1 und 2 | beide oben | wie oben | Zeitliches Grauwertrauschen je Pixel (nur Anhang). |

Auswertung (identisch zum laufenden System, Code aus `ADP_flexible_Roboterzelle/src/tagloc`, Stand `main` 9b0b3bf):

| | Layer 1 (Decke) | Layer 2 (Hand) |
|---|---|---|
| Detektor | `build_detector("tag36h11", "aruco")`, Preset `cam_ceiling` aus `vision_server/server.py`: `perspectiveRemovePixelPerCell = 8`, Ecken-Verfeinerung `subpix` | Preset `cam_flange`: Ecken-Verfeinerung `subpix`, sonst OpenCV-Standard |
| Lage | `tagloc.pose.estimate_tag_pose` (Entzerrung, IPPE) | wie Layer 1 |
| Kalibrierung | `data/calibration/cam_ceiling.json`, `cam_ceiling@2026-10-28T16:54:58`, Fisheye | aus den JSONs (`pi.calibration`), `cam_flange@2026-11-10T10:41:51Z-offline`, Lochkamera |
| OpenCV (Auswertung) | 4.14.0 | 4.14.0 |

Befund zur Auswertung: Bei den 200-mm-Welt-Tags greift die subpix-Verfeinerung des Systems meist nicht (59–76 % ganzzahlige Ecken, Eckenrauschen 1–1,9 px statt 0,15 px bei den 80-mm-Tags). Die Abbildungen zeigen bewusst dieses Verhalten des Systems.

## Reihe 10 (Stand 26.11.2026)

Skriptkette: `Reihe10/extrahieren_reihe10.py` → `Reihe10/csv/reihe10_versuche.csv`, `Reihe10/csv/reihe10_quellen.csv` → `Reihe10/plot_reihe10.py` → `Reihe10/abbildungen/*.pdf` + `Reihe10/tabellen/reihe10_kennzahlen.csv`.

| Abbildung | Layer | Rohdatenordner / Versuche | Herkunft | Inhalt |
|---|---|---|---|---|
| `reihe10_streuung_blatt.pdf` | 1 und 2 | `02_use_case_reihen/main_use-case/reihe_010/`, Posen 1–6 bei 0° (Versuche 11–74, ohne 61–64) | Versuche 11–60 vom 13.11.2026 aus `~/ADP/messdaten` (seit 26.11. je Pose in eigenen Ordnern); Versuche 65–74 vom 26.11.2026 aus Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`, Commit `ce87f94` | Einzelfehler dx/dy je Pose im Blatt-KS, Mittelwerte und 2σ-Ellipsen, beide Layer |
| `reihe10_fehler_x_y.pdf` | 1 und 2 | wie oben, plus Pose 1 bei 180° (Versuche 75–86) | wie oben | Systematischer Fehler in x und y je Pose und Gesamtwert, Mittel ± KI95 |
| `reihe10_kennzahlen.pdf` | 1 und 2 | wie oben | wie oben | Richtigkeit \|μ\| und Präzision σ je Achse, Posen und Gesamtwert |
| `reihe10_180grad.pdf` | 1 und 2 | Pose 1 bei 0° (Versuche 65–74) und 180° (Versuche 75–86) | wie oben | Pose 1 in beiden Tischlagen je Achse und Layer |
| `reihe10_winkel.pdf` | 1 und 2 | wie `reihe10_fehler_x_y` | wie oben | Drehwinkel Δθ je Pose und Gesamtwert (Anhang) |
| `reihe10_posen_karte.pdf` | 1 und 2 | wie `reihe10_fehler_x_y` | wie oben | Tischlagen und Roboterbasis in der Weltebene (Anhang, Kontext) |

Auswertung: Der Ablagefehler `messung.*` wurde online mit `use_case_eval.measure` bestimmt (Zielblatt-Marker ArUco 4x4_50, `solvePnP`) und unverändert aus den JSONs übernommen. Keine Neuberechnung.
Handkamera-Kalibrierung: `cam_flange@2026-11-10T10:41:51Z-offline`.
Dateiliste mit Größe und SHA-256 je JSON: `Reihe10/csv/reihe10_quellen.csv`.
