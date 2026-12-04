# Kalibrierung (Handkamera, Layer 2)

Wie gut ist die Handkamera-Kalibrierung über den Reprojektionsfehler hinaus? Zwei getrennte Teile:
**Intrinsik** (Brett bewegt sich, Kamera steht) und **Extrinsik / Hand-Auge** (Roboter bewegt die Kamera).
Aktive Kalibrierung überall `cam_flange@2026-11-10T10:41:51Z-offline` (in jeder verwendeten JSON per `assert` geprüft).
Ergebnisdateien: `04_handauge_kalibrierung/ergebnis_calibration/cam_flange.json` (RMS Reprojektion 0,274 px, 59 Aufnahmen) und `ergebnis_handeye/cam_flange.json`
(RMS Position 1,412 mm, RMS Rotation 0,257°, verfeinerter Reprojektionsfehler 3,63 px, 59 Aufnahmen).

## Ausführen

```
python Kalibrierung/extrahieren_kalibrierung.py   # --daten, --adp-src; schreibt csv/*.csv
python Kalibrierung/plot_kalibrierung.py          # abbildungen/distanzstuecke.pdf, drehtest.pdf
python Kalibrierung/tabelle_kalibrierung.py       # tabellen/kalibrierung_kennwerte.tex
```

Code: Paket `tagloc` und `use_case_eval` des Messstands (`systemcode_3165885/`, Branch `handauge-schachbrett-offline`, Commit `3165885`), nicht `pupil_apriltags`.

## Distanzstück-Test (`distanzstuecke.pdf`)

Eine Abbildung, zwei Panels mit gemeinsamer y-Achse „gemessen − Soll in mm“, x-Achse jeweils die Soll-Lage des Distanzstücks: (a) Tiefe relativ und (b) seitlich relativ prüfen nur die Intrinsik. Die Höhen in Roboterbasis (Extrinsik) zeigt die Abbildung nicht mehr; sie stehen nur noch in der CSV und in der Tabelle `kalibrierung_kennwerte.tex` und werden durch einen neuen Höhentest mit der aktiven Kalibrierung ersetzt (Messung steht aus). Daten: `csv/distanzstuecke.csv` (je Panel/Serie/Lage Soll, gemessen, Abweichung, Bildnummern; Bezugslage `bezug = 1`). Frühere Einzelabbildung `extrinsik.pdf` entfällt (war die Höhe, jetzt nur noch Tabelle); `intrinsik_bilder.csv`/`extrinsik_hoehen.csv` sind in `distanzstuecke.csv` aufgegangen (nur noch Lagenmittel, keine Einzelbilder).

### Intrinsik (Panels a, b)

Rohdaten (alle 1920x1080, Kamera steht ~0,35 m über dem Tisch, Roboter eingeschaltet in Pose P):
Tiefe `01_roboter_wiederholgenauigkeit/rohdaten/2026-11-10_143616/02_rauschen/r_001..r_040`,
seitlich x `.../2026-12-04_102510/02_rauschen/r_001..r_060`, seitlich y `.../2026-12-04_113728/02_rauschen/r_001..r_070`.
Methode wie `auswertung_bisher/distanztest_20261110.md` (dort die frühere Auswertung; hier mit dem Systemcode und der CSV-Kette reproduziert).

- ChArUco 11x7, `tagloc.boards.detect_board` (Ecken), Pose wie `estimate_board_pose` (IPPE, LM-Verfeinerung, Entzerrung mit der aktiven Kalibrierung).
  Maßstab des Bretts gemessen: x 274,8 mm / 11 Felder, y 174,7 mm / 7 Felder (y über eigenen Faktor auf die Objektpunkte), Markerverhältnis 0,0185/0,025 wie in der Kalibrierkonfiguration.
- Distanzstücke 19,9 / 39,8 / 59,7 mm (Profile mit Messschieber gemessen, **keine kalibrierten Endmaße**): die Sollwerte tragen selbst eine Unsicherheit von einigen hundertstel Millimetern.
- **Tiefe** `r_001..r_040`: 4 Läufe à 10 Bilder (ohne / 19,9 / 39,8 / 59,7 mm). Abstand = |n·t| (Kamera zur Brettebene). Panel (a): Abstand relativ zur Lage 19,9 mm (Bezug, Abweichung 0 per Definition), dann 39,8 und 59,7 mm; Maßstabsfehler = Gerade durch den Ursprung (Bezug 19,9 mm).
  **Lauf 0 (ohne Distanzstück) verworfen**, `verworfen = 1` in der CSV: Abstand 16,98 mm statt 19,9 mm unter dem Lauf 19,9 (konstanter Versatz 2,9 mm, also kein Maßstabsfehler), Brett 1,4° geneigt (sonst ≤ 0,14°), Abstandsstreuung 125 µm statt ~10 µm; das Brett lag nicht ruhig/plan auf.
- **Seitlich** (Stand 04.12.2026, ersetzt die Seitenreihen vom 10.11. in `2026-11-10_143616/r_041..r_087`): je Reihe Anschlag → 19,9 → 39,8 → 59,7 → 79,6 mm → zurück an den Anschlag, je Lage 10 Bilder (Tabelle `LAGEN` in `extrahieren_kalibrierung.py`, Zuordnung laut Nutzer).
  x-Reihe `2026-12-04_102510`: Brett bei 0°, Verschiebung entlang Brett-x (im Bild waagrecht). y-Reihe `2026-12-04_113728`: Brett bei 0°, Verschiebung entlang Brett-y (im Bild senkrecht durch die Mitte, Brett immer ganz im Bild, alle 60 Ecken); `r_051–060` = Lage 39,8 wiederholt.
  Ausgewertet wird die Lage der Brettmitte entlang der Brettachse der Reihe (Mittel der Brettachse im Kamerarahmen).
  Panel (b): Lage relativ zur Lage 19,9 mm (Bezug, Abweichung 0 per Definition) minus Soll. Die Lage am Anschlag hat keinen Sollwert (nicht nachgemessen, lag an beiden Tagen verschieden) und geht nur als Rückkehr ein (Panel `anschlag` in der CSV: letzte minus erste Anschlag-Lage; x +0,075 mm, y −0,118 mm).
  Maßstabsfehler = Steigung der Geraden (Lagenmittel gegen Soll, freier Achsenabschnitt) − 1 über die Distanzstück-Lagen mit `im_massstab = 1`; Rest = RMS der Lagenmittel zur Geraden.
  **x bei 79,6 mm nicht im Maßstab** (`im_massstab = 0`, in der Abbildung hohler Marker): Das Brett ist dort um 0,70 Grad gegen die erste Lage verdreht (übrige Lagen ≤ 0,16 Grad) und liegt damit nur über eine Ecke an; Abweichung +0,905 mm. Eine Korrektur über den Eckkontakt (halbe Brettkante · sin Drehwinkel) würde die x-Werte auf ≤ 0,09 mm bringen, verschlechtert aber die y-Reihe (bis 0,36 mm) und wird deshalb nicht angewendet.
  Spalte `drehung_rel_grad` = Drehung des Bretts um die Kameraachse relativ zur ersten Anschlag-Lage.
- Ergebnis (04.12.2026): x Abweichungen 0 / +0,292 / +0,039 mm (+0,905 verdreht), Maßstab +0,10 %, Rest 0,129 mm; y 0 / +0,013 / −0,002 / −0,014 mm, 39,8 wiederholt −0,081 mm, Maßstab ±0,00 %, Rest 0,033 mm. Tiefe unverändert (19,954 / 39,792 mm, +0,04 %).
- Verworfen: y-Reihe `2026-12-04_110058` (Brett zwischen den Lagen bis 0,53 Grad verdreht, Sprung −0,5 mm zwischen 39,8 und 59,7; wiederholt als `2026-12-04_113728`). Frühere Seitenreihen 10.11.: y lief zum unteren Bildrand (bei 39,8/59,7 nur 50 Ecken, +0,46 mm), daher wiederholt.

**Nicht umgesetzt: Vergleich mit der Werks-Intrinsik der D415.** Im Datenbestand steht für 1920x1080 nur `fx 1369,8, Verzeichnung 0` in der Auswertung (md); die vollständige Werks-Matrix (fy, cx, cy) liegt nicht in den Rohdaten (nur die Werks-Matrix für 640x480 in `04_.../intrinsik_ergebnis.md`). Ohne die vollständige Matrix wird nichts erfunden; der Vergleich entfällt.

## Extrinsik

### Höhe der Distanzstücke in Roboterbasis (nur Tabelle, nicht in `distanzstuecke.pdf`)
`r_001..r_040`: z der Brettmitte in Roboterbasis = Roboterpose (`client.actual.flangeInBase`) · Hand-Auge (`pi.hand_eye.content.poseFlangeCam`) · Brettpose. Messwerte 19,345 / 39,426 / 59,095 mm gegen Soll 19,9 / 39,8 / 59,7 (entspricht dem Nachtrag der md: 19,35 / 39,43 / 59,10).
Enthält Hand-Auge, Roboter, Intrinsik und die Distanzstück-Maße; die Streuung je Lage ist ≤ 6 µm, die Abweichung (−0,37 bis −0,60 mm) ist also systematisch. Lauf 0 (ohne Distanzstück) ist verworfen und nicht in der CSV.

### Vergleich mit der CAD-Soll-Position der Kamera (Tabelle `kalibrierung_kennwerte.tex`)
Position des RGB-Optikzentrums im Flanschrahmen aus der aktiven Hand-Auge-Kalibrierung (`poseFlangeCam.position`, berechnet in `extrahieren_kalibrierung.py`): (−47,32; −34,24; 60,26) mm, gegen CAD-Soll (−50,0; −35,0; 58,65) mm: Δ = (+2,68; +0,76; +1,61) mm. Vorzeichenkonvention von Hand-Auge und CAD-Angabe stimmt überein (kein Vorzeichen gedreht). Die CAD-Konstanten stehen mit Kommentar im Extraktionsskript (`CAD_MM`) und in `kalibrierung_ergebnis.csv` (Gruppe `cad_soll_mm`).
CAD-Quellen: Franka „RealSenseD435 Camera Mount“ (STEP) und Anleitung R02241 v1.1 (Kameramitte 50 mm radial von der Flanschachse, Rückseite 40 mm unter der Oberseite der Halterung); Intel D415 Datenblatt Rev. 023 (RGB 35 mm von der Gehäusemitte, Tiefenursprung 1,1 mm hinter dem Glas); D415-Werksextrinsik (RGB 0,2 mm hinter dem Tiefenursprung). Tiefe: 40 + 20 − 1,3 = 58,65 mm.
**Offener Punkt:** Lage der Flanschebene relativ zur Oberseite der Halterung ist nicht bemaßt (die 20 mm sind angenommen); die Differenz in z enthält diese Unsicherheit.

### Drehtest um die optische Achse (`drehtest.pdf`)
Reihen `02_use_case_reihen/rwg_branch/reihe_900`, `902`, `904`, je 12 Versuche, Schema `wsc.optical-axis-test/1`.
Die Auswertung des Frontends/Systems für diesen Test wurde in `webskillcomposition` und im ADP-Repo (Stand `3165885`, `doc/`) **nicht gefunden**; die Methode ist daher die Idee des Tests:
Die Kamera dreht sich um ihre optische Achse. Mit idealem Hand-Auge X bleibt das Zielblatt `T_Basis_Blatt = T_Basis_Flansch · X · T_Kamera_Blatt` für jeden Winkel am selben Ort.

- `T_Basis_Flansch` = `client.reachedFlangeInBase`, X = `pi.hand_eye.content.poseFlangeCam`.
- `T_Kamera_Blatt`: `cv2.solvePnP` (IPPE + LM) auf den **rohen Eckpixeln der Blattmarker 0–3** (`messung.zwischenwerte.marker.*.eckenRohPx`, vorher mit `tagloc.lens` entzerrt), Blattgeometrie aus `use_case_eval.target` (20 mm, Mittelpunkte ±45 mm), wie `use_case_eval.measure`; ohne die dortige Kantenverfeinerung (braucht das Bild).
- Abweichung der Blattmitte vom Mittel über alle Winkel in **x/y der Roboterbasis** (die Kamera blickt annähernd senkrecht nach unten, Blickrichtung bis 4,9 Grad von −z; Projektionsfehler < 0,4 %).
  Kennwert ist der **RMS-Abstand** der 12 Punkte vom Mittelpunkt (bei einem reinen seitlichen Fehler von X = Kreisradius). Die frühere Kåsa-Kreisanpassung entfällt in Abbildung und Tabelle (Werte praktisch gleich).
  **Kippen** = Kreisradius (Kåsa) der Blattnormale in der x/y-Ebene, in Grad (Kegelhalbwinkel).
- Abbildung: Punkte in Winkelreihenfolge zu einer geschlossenen Bahn verbunden, Raute = 0 Grad. Achsen Δx/Δy in mm (Roboterbasis).
  Auffälliger Einzelwert Reihe 902 bei 120 Grad (letzter Winkel vor Umkehr der Drehrichtung, Δz −0,69 mm) ist rot markiert, bleibt aber in der Rechnung (`AUSREISSER` in `plot_kalibrierung.py`).
- Arbeitsabstand = Höhe der Kamera über dem Blatt |n·t| (Mittel der 12 Versuche): 902: 222,7 mm, 900: 347,6 mm, 904: 533,9 mm (Abstand entlang der Achse 223,1 / 347,8 / 535,3 mm). Kamera in 904 nahe z = 0 der Basis, Blatt tiefer.
- Ergebnis (RMS-Abstand / Kippen): 222,7 mm: 1,46 mm / 0,49°; 347,6 mm: 0,61 mm / 0,61°; 533,9 mm: 1,29 mm / 0,57°. Kein monotoner Zusammenhang mit dem Abstand.
- Form: Die Bahnen sind gestreckt statt kreisförmig (Hauptachsen-Std 0,83/1,28, 0,38/0,51, 0,48/1,26 mm). Ein reiner Fehler von X ergäbe einen Kreis; die Streckung deutet auf einen Anteil, der von der Gelenkstellung abhängt (Kinematik), nicht geprüft.
- Grenzen: Das Rauschen der Blattpose (4 Marker à 20 mm, Pixel-Ecken) geht direkt ein. Die Drehachse ist die der Referenzpose, nicht die wahre Kameraachse.

Nicht verwendet: Höhentest `03_messkette/hoehentest` (alte Kalibrierung `cam_flange@2026-09-23`).
