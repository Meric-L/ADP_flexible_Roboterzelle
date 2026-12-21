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
| `positionsrauschen_layer2.pdf` | 2 | `03_messkette/LV2_Messrauschen/lauf_003` | Repo `ADP_flexible_Roboterzelle`, Branch `roboter-wiederholgenauigkeit`, Commit `e9e3736` | 30 Bilder 1920×1080 mit JSON (`r_001`–`r_030`), 27.11.2026 09:24:08–09:24:58, Roboter in einer Stellung (Gruppe `statisch`). Tag 2 (80 mm), Abstand ≈ 0,35 m, Kalibrierung `cam_flange@2026-11-10T10:41:51Z-offline` in allen 30 JSONs gleich. Darstellung wie ein Layer-1-Panel (Δx, Δy in µm, 2σ-Ellipse, projizierte Blickrichtung, σ quer/entlang). |
| `positionsrauschen_vergleich.pdf` | 1 und 2 | beide oben | wie oben | Zusammenfassung beider Layer. |
| `bildrauschen.pdf` | 1 und 2 | beide oben | wie oben | Zeitliches Grauwertrauschen je Pixel (nur Anhang). |

Auswertung (identisch zum Messstand, Code aus `ADP_flexible_Roboterzelle/src/tagloc`, Branch `handauge-schachbrett-offline`, Commit `3165885`, Kopie im Repo unter `Rauschen/systemcode_3165885/`; Stand der Neuberechnung 28.11.2026). Eingelesene Rohdateien mit sha256: `Rauschen/csv/rauschen_quellen.csv` und `Rauschen/csv/positionsrauschen_quellen.csv`.

| | Layer 1 (Decke) | Layer 2 (Hand) |
|---|---|---|
| Detektor | `build_detector("tag36h11", "aruco")`, Preset `cam_ceiling` aus `vision_server/server.py` (3165885): `perspectiveRemovePixelPerCell = 8`, **keine** Subpixel-Ecken | Preset `cam_flange`: Ecken-Verfeinerung `subpix`, sonst OpenCV-Standard |
| Lage | `tagloc.pose.estimate_tag_pose` (Entzerrung, IPPE) | wie Layer 1 |
| Kalibrierung | `data/calibration/cam_ceiling.json` (Snapshot 3165885), `cam_ceiling@2026-10-28T16:54:58`, Fisheye | aus den JSONs (`pi.calibration`), `cam_flange@2026-11-10T10:41:51Z-offline`, Lochkamera |
| OpenCV (Auswertung) | 4.14.0 | 4.14.0 |

Hinweis: Die frueheren Staende dieser CSVs (Layer 1 mit subpix, Stand `main` 9b0b3bf) entsprachen nicht dem Messstand, in dem `cam_ceiling` keine Subpixel-Ecken hat; `positionsrauschen_layer1` und `rauschen_position.csv` (Layer 1) wurden deshalb neu berechnet. Layer 2 ist unveraendert.

### Positionsrauschen: Kamerapose, Modulposition, Tagpose (Stand 28.11.2026)

Skripte: `Rauschen/extrahieren_positionsrauschen.py` → `Rauschen/csv/kamerapose_layer1.csv`, `modulposition_layer1.csv`, `tagpose_layer2.csv` (+ `positionsrauschen_quellen.csv` mit sha256) → `Rauschen/plot_positionsrauschen.py` (Abbildungen, nur `ecken == pixel`) und `Rauschen/tabelle_positionsrauschen.py` (Tabellen `Rauschen/tabellen/*.tex`).
Änderung 28.11.2026: `modulposition_layer1.pdf` und `tagpose_layer2.pdf` ohne Text unter den Panels (σ-Werte stehen in den Tabellen bzw. der Konsolenausgabe; h im LaTeX-Caption), `tagpose_layer2` ohne `lauf_004` (Entscheidung des Nutzers; auch aus CSV und Quellen-CSV entfernt), 5 Panels in 3 + 2. Neue Spalte `ecken` in `kamerapose_layer1.csv` und `modulposition_layer1.csv`.
Code: Branch `handauge-schachbrett-offline`, Commit `3165885` (Snapshot), `tagloc.localize.localize_camera` (Joint-PnP, `samples_per_job = 3` im Betrieb, hier je Einzelbild), `locate_modules`, `tagloc.geometry.point_on_ray_at_height`. Tagkarte `config/tagmap.json` (Welt-Tags 583–586, 200 mm, z = 0) desselben Stands.

| Abbildung | Layer | Rohdatenordner | Inhalt |
|---|---|---|---|
| `kamerapose_layer1.pdf` | 1 | `03_messkette/LV1_Messrauschen/lauf_001` (25 Bilder, Detektor `cam_ceiling` ohne subpix, Kalibrierung `cam_ceiling@2026-10-28T16:54:58`) | Kamerapose je Bild: gemeinsam (alle vier Welt-Tags) gegen je einzelner Welt-Tag |
| `modulposition_layer1.pdf` | 1 | wie oben, Tags 1 und 3 | Modulposition `voll3d` gegen `strahl_hoehe` (Frontend `cellModules.ts`, `pointOnRayAtHeight`, Repo `webskillcomposition`, Branch `handauge-schachbrett-offline`); h aus Modulkatalog Revision 38 (27.11.2026): Tag 1 989 mm, Tag 3 781 mm |
| `tagpose_layer2.pdf` | 2 | `03_messkette/LV2_Messrauschen/lauf_003` (Tag 2, 30 Bilder mit JSON) und `lauf_005`–`lauf_008` (je 30 PNG ohne JSON; Welt-Tag 583, 584, 585, 586; `lauf_004` ausgeschlossen; Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`, Commit `3165885`, `data/rauschen`) | Tagpose im Kamerarahmen quer zur Blickrichtung (Panels: Tag 2 / lauf_003, 583 / lauf_005, 584 / lauf_006, 585 / lauf_007, 586 / lauf_008) |

Annahmen: Kalibrierung für `lauf_005`–`lauf_008` = die aus den JSONs von `lauf_003` (`cam_flange@2026-11-10T10:41:51Z-offline`, in allen 30 JSONs identisch, per assert geprüft), da gleicher Tag und keine JSONs; Detektor `cam_flange` mit subpix. Katalog-Höhe h gehört zum Katalogstand vom 27.11.2026, nicht zur Messung vom 26.11.

| Tabelle (`Rauschen/tabellen/`) | Layer | Rohdatenordner | Inhalt |
|---|---|---|---|
| `systematik_layer1.tex` | 1 | `03_messkette/LV1_Messrauschen/lauf_001` (25 Bilder) | Reprojektionsfehler (Mittel, Maximum) der gemeinsamen Kamerapose gegen je einzelnen Welt-Tag 583–586, Ecken `pixel` und `subpix`; mittleres z der Modul-Tags 1, 3 (`voll3d`) gegen Katalog-h |
| `subpix_vergleich_layer1.tex` | 1 | wie oben | σ je Einzelbild: Kamerapose, Modul-Tags 1, 3 (`strahl_hoehe`, Gieren), gemeinsamer Reprojektionsfehler; Detektor `cam_ceiling` (Betrieb, `pixel`) gegen `cam_ceiling` plus Subpixel-Ecken (`subpix`, Vergleich für den Ausblick), `perspectiveRemovePixelPerCell = 8` in beiden; Faktor = σ_pixel / σ_subpix |

Beide Tabellen lesen nur die CSVs (Spalte `ecken`); gleiche 25 Bilder, gleiche Kalibrierung, gleiche Tagkarte.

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

## Kalibrierung Handkamera (Stand 28.11.2026)

Skripte: `Kalibrierung/extrahieren_kalibrierung.py` → `Kalibrierung/csv/distanzstuecke.csv`, `drehtest_versuche.csv`, `kalibrierung_ergebnis.csv` (+ `kalibrierung_quellen.csv` mit sha256) → `Kalibrierung/plot_kalibrierung.py` (Abbildungen) und `Kalibrierung/tabelle_kalibrierung.py` (`Kalibrierung/tabellen/kalibrierung_kennwerte.tex`).
Code: Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`, Commit `3165885` (`tagloc`, `use_case_eval`; Kopie unter `Kalibrierung/systemcode_3165885/`). Kalibrierung in allen JSONs `cam_flange@2026-11-10T10:41:51Z-offline` (geprüft), Ergebnisdateien `04_handauge_kalibrierung/ergebnis_calibration|ergebnis_handeye/cam_flange.json`.

| Abbildung | Layer | Rohdatenordner | Versuche/Bilder | Detektor/Einstellungen |
|---|---|---|---|---|
| `distanzstuecke.pdf` | 2 | (a) Tiefe `01_roboter_wiederholgenauigkeit/rohdaten/2026-11-10_143616/02_rauschen`; (b) seitlich x `.../2026-12-04_102510/02_rauschen`, seitlich y `.../2026-12-04_113728/02_rauschen` (Herkunft: Repo `ADP_flexible_Roboterzelle`, Branch `roboter-wiederholgenauigkeit`, Commits `9149602` und `57c0acb`) | (a) `r_011`–`r_040` (Lauf 0 `r_001`–`r_010` verworfen); (b) x `r_001`–`r_060`, y `r_001`–`r_070`, je Lage 10 Bilder (Anschlag, 19,9, 39,8, 59,7, 79,6 mm, Anschlag; y zusätzlich 39,8 wiederholt) | ChArUco 11x7 (`DICT_5X5_100`), `tagloc.boards.detect_board`, Pose IPPE+LM wie `estimate_board_pose`, Brett 274,8 mm / 11 (x), 174,7 mm / 7 (y), Marker/Feld 0,0185/0,025; Distanzstücke 19,9 / 39,8 / 59,7 / 79,6 mm (Messschieber); seitlich Bezug Lage 19,9 mm, Anschlag nur als Rückkehr, x bei 79,6 mm (Brett 0,7 Grad verdreht) markiert und nicht im Maßstab; verworfen: y `2026-12-04_110058` (Brett bis 0,53 Grad verdreht) und die Seitenreihen vom 10.11. (`r_041`–`r_087`, y bis zum Bildrand); die Höhe in Roboterbasis (`client.actual.flangeInBase` · `pi.hand_eye.content.poseFlangeCam` · Brettpose) steht nur in CSV und Tabelle, nicht in der Abbildung (Ersatz: neuer Höhentest mit aktiver Kalibrierung, steht aus); Werks-Intrinsik-Vergleich entfällt (Matrix unvollständig) |
| `drehtest.pdf` | 2 | `02_use_case_reihen/rwg_branch/reihe_900`, `reihe_902`, `reihe_904` | je `versuch_001`–`versuch_012` (JSON und Kontrollfoto-PNG) | seit 12.12.2026 Blattpose aus dem Kontrollfoto mit `use_case_eval.measure.sheet_pose` (src/ dieses Repos, Kanten verfeinert wie `measure_trial`; vorher Rohecken `messung.zwischenwerte` ohne Verfeinerung), `T_Basis_Flansch` = `client.reachedFlangeInBase`, Kreisanpassung (Kåsa) in der Ebene senkrecht zur optischen Achse |

## Roboter-Wiederholgenauigkeit (Stand 28.11.2026)

Skriptkette: `Roboter/extrahieren_roboter.py` → `Roboter/csv/roboter_bilder.csv`, `Roboter/csv/roboter_quellen.csv` (sha256) → `Roboter/plot_roboter.py` (Abbildung) und `Roboter/tabelle_roboter.py` (`Roboter/tabellen/roboter_kennwerte.tex`); Kennzahlen in `Roboter/roboter_kern.py`.

| Abbildung/Tabelle | Layer | Rohdatenordner | Versuche/Bilder | Herkunft | Kalibrierung | Detektor/Einstellungen |
|---|---|---|---|---|---|---|
| `wiederholgenauigkeit.pdf` (2 Teilbilder: (a) Auto-Zyklen, (b) Hand-Zyklen, CSV `Roboter/csv/roboter_rueckkehr.csv`), `roboter_kennwerte.tex` | 2 (Handkamera) | `01_roboter_wiederholgenauigkeit/rohdaten/2026-11-09_160215/02_rauschen` (Lauf 1), `.../03_zyklen_auto`; `.../2026-11-09_163746/04_zyklen_hand` (Tabelle und Teilbild b) | `r_001`–`r_027`; Auto 99 Bilder (97 gültig, 34 Zyklen); Hand 84 Bilder (83 gültig, 29 Zyklen) | Messung 09.11.2026; Methode aus Repo `ADP_flexible_Roboterzelle`, Branch `roboter-wiederholgenauigkeit`, Commit `e9e3736` (`bericht.py`, `repeatability_eval/metrics.py`) | keine (Homographie Bild → Brettebene, nur Streuung); Flansch aus `client.actual.flangeInBase` | Live-Messung im Bild-JSON (`messung.centerOnBoardMm`), ChArUco 11x7 `DICT_5X5_100`, 60 Ecken, 640x480; ISO 9283 RP = l̄ + 3·S_l, Burst-Mittel je Zyklus; beide Tests fahren P über Gelenkziele (`client.target.joints` = eingelernt): Gelenk-Wiederholgenauigkeit (unidirektional bzw. aus verschiedenen Richtungen), nicht der kinematische Modellfehler |
| `roboter_laufversatz.csv` (Tabelle, nur Konsole/CSV) | 2 (Handkamera) | `01_roboter_wiederholgenauigkeit/rohdaten/2026-11-09_160215/03_zyklen_auto` | 34 Zyklen in 4 Läufen (12/14/3/5) | wie `wiederholgenauigkeit.pdf` | ohne (Homographie) | Versatz der Laufmittel Kamera 2D / Flansch 3D, RP gepoolt gegen je Lauf zentriert; `Roboter/tabelle_roboter.py` → `roboter_kern.lauf_versatz` |

## Roboter-Kinematik (Stand 28.11.2026)

**Nicht in der Ausarbeitung verwendet (28.11.2026):** Versuch nicht sauber ausgeführt. Der Greifer hielt ein festgeschraubtes Item-Profil und ist dabei verrutscht (gemeldete Flanschlage 6–10 mm verschieden); die Einspannung kann elastische Verformungen erzeugen, die die Gelenkwinkel nicht zeigen. Skripte bleiben für eine Wiederholung (Roboter frei, gleiche Flanschpose mit verschiedenen Ellbogenstellungen).


Skriptkette: `Roboter/extrahieren_kinematik.py` → `Roboter/csv/kinematik_bilder.csv`, `kinematik_stellungen.csv`, `kinematik_quellen.csv` (sha256) → `Roboter/plot_kinematik.py` (Abbildung) und `Roboter/tabelle_kinematik.py` (`Roboter/tabellen/kinematik.tex`).

| Abbildung/Tabelle | Layer | Rohdatenordner | Versuche/Bilder | Herkunft | Kalibrierung | Detektor/Einstellungen |
|---|---|---|---|---|---|---|
| `kinematik.pdf`, `kinematik.tex` | 2 (Handkamera) | `01_roboter_wiederholgenauigkeit/rohdaten/2026-11-26_120133_kinematik/02_rauschen` | `r_021`–`r_070` (5 Gelenkstellungen à 10 Bilder, festes Brett) | Messung 26.11.2026; Code Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`, Commit `3165885` (Kopie `Kalibrierung/systemcode_3165885/`) | `cam_flange@2026-11-10T10:41:51Z-offline` (Intrinsik `pi.calibration.content`, Hand-Auge `pi.hand_eye.content`, in jeder JSON geprüft) | ChArUco 11x7 `DICT_5X5_100`, `tagloc.boards.detect_board`, Entzerrung + IPPE+LM, Brett 274,8 mm / 11 (x), 174,7 mm / 7 (y), Marker/Feld 0,0185/0,025; `T_Basis_Brett = client.actual.flangeInBase · poseFlangeCam · T_Kamera_Brett`; 1920x1080 |

## Reihe 11 (Modullage)

Skriptkette: `Reihe11/extrahieren_reihe11.py` → `Reihe11/csv/reihe11_lage.csv`, `Reihe11/csv/reihe11_quellen.csv` → `Reihe11/plot_reihe11.py` → `Reihe11/abbildungen/modullage.pdf` + `Reihe11/tabellen/modullage.tex`, `modullage_kennzahlen.csv`.

| Abbildung/Tabelle | Layer | Rohdatenordner, Versuche | Herkunft | Kalibrierung | Detektor/Einstellungen |
|---|---|---|---|---|---|
| `modullage.pdf`, `modullage.tex` | 1 und 2 | `02_use_case_reihen/main_use-case/reihe_011/`, alle 7 Posenordner (Versuche 1–40, 42–50, 65–86 `r10_…`; ohne 41 und 75; je Layer nur verschiedene Messungen) | Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`; Reihe 11 Commit `3165885`, `r10_…` Commit `ce87f94` | Handkamera `cam_flange@2026-11-10T10:41:51Z-offline` (je Versuch in der JSON); Deckenkamera wie im System | System-Messung aus der Versuchs-JSON (`client.table`, `client.baseInWorld`), kein eigener Detektor |

Ausgewertet wird die Tischlage relativ zur Roboterbasis (`inv(client.baseInWorld) · client.table.pose`); Weltrahmen-Streuung nur in `modullage_kennzahlen.csv`. Tisch nach Versuch 8 beim Ausmessen angestoßen (ca. 10 mm, 2,5°), Versuche 9–10 als eigene Tischlage gewertet; Ablagefehler aller fünf Versuche unverändert 7,2–7,4 mm (Pose 3 = `pose1_v001-010`, getrennt als 3a/3b; Layer-1-Versuche 1–5 gehören zu 3a).

Versuch 75 (`r10_pose1_180grad_v075-086`, Layer 1) ausgeschlossen: Layer-1-Versuch ohne eigenen Scan der Basis (`baseInWorld` bitgleich mit dem vorangehenden Layer-2-Lauf, Tisch relativ zur Basis ca. 45 mm daneben), Regel im Extraktionsskript.

Dateiliste mit Größe und SHA-256 je JSON: `Reihe11/csv/reihe11_quellen.csv`.

### Reihe 11 (Ablagefehler, Raumskizze)

Skriptkette: `Reihe11/extrahieren_reihe11.py` → `Reihe11/csv/reihe11_ablage.csv`, `reihe11_raum.csv`, `reihe11_quellen.csv` → `Reihe11/auswerten_iso9283.py` (ablage-CSV → `Reihe11/csv/reihe11_iso9283.csv`, WF3/FF9 als Kreis nach ISO 9283: AP und RP = l̄ + 3 S_l je Pose, RP gepoolt; Pose 4 nicht gewertet, seit 21.12.2026; vorher 95-%-Radius aus `auswerten_r95.py`) → `Reihe11/plot_ablage.py` → `Reihe11/abbildungen/ablage.pdf`, `drehung.pdf`, `raumskizze.pdf`, `raumskizze_ohne_richtungen.pdf` + `Reihe11/tabellen/ablage.tex`.

| Abbildung/Tabelle | Layer | Rohdatenordner, Versuche | Herkunft | Kalibrierung | Detektor/Einstellungen |
|---|---|---|---|---|---|
| `ablage.pdf`, `drehung.pdf`, `ablage.tex` | 1 und 2 | `02_use_case_reihen/main_use-case/reihe_011/`, alle 7 Posenordner, gleiche Versuche wie Modullage (ohne 41 und 75), alle Einzelversuche | Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`; Commit `3165885` (Reihe 11), `ce87f94` (`r10_…`) | Handkamera `cam_flange@2026-11-10T10:41:51Z-offline` | Ablagefehler `messung.dx_mm/dy_mm/dtheta_deg/r_mm` (Blatt-KS) aus der Versuchs-JSON, Statistik ISO 5725; Tabelle zusätzlich AP, RP (ISO 9283) und k/n im 5-mm-Kreis aus `reihe11_iso9283.csv`, Pose 4 markiert und nicht gewertet |
| `ablage_posen.pdf`, `ablage_posen_layer2.pdf`, `ablage_systematik.pdf` | 1 und 2 | wie `ablage.pdf` (alle Einzelversuche, ohne 41 und 75); Skript `Reihe11/plot_ablage_posen.py` liest nur `reihe11_ablage.csv` | wie `ablage.pdf` | wie `ablage.pdf` | Einzelablagen `messung.dx_mm/dy_mm/dtheta_deg` (Blatt-KS); Basisrichtungen aus `baseInWorld`, `plan.placeInBase`, `tagPositions` (Tag 3); für die Systematik gedreht um `rel_yaw_deg` (Tisch-Yaw relativ zur Roboterbasis) |
| `raumskizze.pdf` | 1 und 2 | wie oben (Tisch- und Basislage Layer 2, Tischmaße `place.measurement.size`); Welt-Tags `Rauschen/systemcode_3165885/config/tagmap.json`; Deckenkamera `Rauschen/csv/kamerapose_layer1.csv` (Lösung joint) | wie oben; Rauschen-Serie siehe dort | wie oben | Systemmessung, kein eigener Detektor; Ablagepunkt und Tag 3 je Lage (Mittel Layer 2) in `reihe11_raum.csv` |
| `raumskizze_ohne_richtungen.pdf` | 1 und 2 | wie `raumskizze.pdf`, ohne Linien Ablagepunkt/Tag → Roboterbasis (Thesis Abb. 5.5, `fig:raumskizze`) | wie oben | wie oben | Roboter in `Roboter`-Farbe (blau), Deckenkamera in Layer-1-Farbe |

Posen 1 und 2 = 180°-Test (gleiche Tischposition, Tisch um 180° gedreht). Pose 3b in der Raumskizze nicht gezeichnet.

### Reihe 11: Zerlegung des Layer-2-Ablagefehlers
Skriptkette: `Reihe11/extrahieren_zerlegung.py` → `Reihe11/csv/reihe11_zerlegung.csv`, `reihe11_zerlegung_quellen.csv` → `Reihe11/plot_zerlegung.py` → `Reihe11/abbildungen/zerlegung.pdf`.

| Abbildung | Layer | Rohdaten | Herkunft | Kalibrierung | Detektor/Einstellungen |
|---|---|---|---|---|---|
| `zerlegung.pdf` | 2 | `02_use_case_reihen/main_use-case/reihe_011/`, alle 7 Posenordner, nur `precision = precise` (Versuche 1–40, 42–50, 65–86 `r10_…`, ohne 41), JSON und Kontrollfoto-PNG je Versuch | Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`; Commit `3165885` (Reihe 11), `ce87f94` (`r10_…`) | Handkamera `cam_flange@2026-11-10T10:41:51Z-offline` (je Versuch in der JSON), Hand-Auge `client.poseFlangeCam` | Kamerazentrum C aus solvePnP (IPPE + LM) auf den Blattmarkern des Kontrollfotos mit dem Systemcode `use_case_eval`/`tagloc` (`Kalibrierung/systemcode_3165885`); Ablagefehler `messung.dx_mm/dy_mm`; Soll-/Ist-Kamerapose aus `route[role=photo].flangeInBase` und `actual.flangeInBase`; L = C − dcam, A = e − L (Annahmen in `Reihe11/README.md`) |

Dateiliste mit Größe und SHA-256 je JSON und PNG: `Reihe11/csv/reihe11_zerlegung_quellen.csv`.

### Tag einmessen (Anhang G)
Skriptkette: `Tag_einmessen/extrahieren_tag_einmessen.py` → `Tag_einmessen/csv/tag_einmessen_geometrie.csv`, `tag_einmessen_kanten.csv`, `tag_einmessen_quellen.csv` → `Tag_einmessen/plot_tag_einmessen.py` → `Tag_einmessen/abbildungen/tag_einmessen_aufnahme.pdf`.

| Abbildung | Layer | Rohdaten | Herkunft | Kalibrierung | Detektor/Einstellungen |
|---|---|---|---|---|---|
| `tag_einmessen_aufnahme.pdf` | 2 | `Anhang_D_Tag_einmessen/cam_flange_20261214-151343.png` (eines von vier Rohbildern, 14.12.2026, Tag 3) | Repo `ADP_flexible_Roboterzelle`, Branch `main`, Systemcode `src/tagloc` (Commit `7c303bc`) | Handkamera `cam_flange@2026-11-10T10:41:51Z-offline` (`data/calibration/cam_flange.json`) | Preset `cam_flange` (cv2.aruco, tag36h11, Subpixel `subpix`, 80 mm); Kantensuche `measure_reference_lines` mit Startwert im Tag-KS, bewusst um 4 mm/1° versetzt (Annahmen in `Tag_einmessen/README.md`) |
