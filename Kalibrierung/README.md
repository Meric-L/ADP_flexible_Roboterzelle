# Kalibrierung (Handkamera, Layer 2)

Wie gut ist die Handkamera-Kalibrierung über den Reprojektionsfehler hinaus? Zwei getrennte Teile:
**Intrinsik** (Brett bewegt sich, Kamera steht) und **Extrinsik / Hand-Auge** (Roboter bewegt die Kamera).
Aktive Kalibrierung überall `cam_flange@2026-11-10T10:41:51Z-offline` (in jeder verwendeten JSON per `assert` geprüft).
Ergebnisdateien: `04_handauge_kalibrierung/ergebnis_calibration/cam_flange.json` (RMS Reprojektion 0,274 px, 59 Aufnahmen) und `ergebnis_handeye/cam_flange.json`
(RMS Position 1,412 mm, RMS Rotation 0,257°, verfeinerter Reprojektionsfehler 3,63 px, 59 Aufnahmen).

## Ausführen

```
python Kalibrierung/extrahieren_kalibrierung.py   # --daten, --adp-src; schreibt csv/*.csv
python Kalibrierung/plot_kalibrierung.py          # abbildungen/distanzstuecke.pdf, extrinsik.pdf, drehtest.pdf
python Kalibrierung/tabelle_kalibrierung.py       # tabellen/kalibrierung_kennwerte.tex
```

Code: Paket `tagloc` und `use_case_eval` des Messstands (`systemcode_3165885/`, Branch `handauge-schachbrett-offline`, Commit `3165885`), nicht `pupil_apriltags`.

## Intrinsik: Distanzstück-Test (`distanzstuecke.pdf`)

Rohdaten `01_roboter_wiederholgenauigkeit/rohdaten/2026-11-10_143616/02_rauschen/r_001..r_087`, 1920x1080, Kamera steht ~0,34 m über dem Tisch.
Methode wie `auswertung_bisher/distanztest_20261110.md` (dort die frühere Auswertung; hier mit dem Systemcode und der CSV-Kette reproduziert).

- ChArUco 11x7, `tagloc.boards.detect_board` (Ecken), Pose wie `estimate_board_pose` (IPPE, LM-Verfeinerung, Entzerrung mit der aktiven Kalibrierung).
  Maßstab des Bretts gemessen: x 274,8 mm / 11 Felder, y 174,7 mm / 7 Felder (y über eigenen Faktor auf die Objektpunkte), Markerverhältnis 0,0185/0,025 wie in der Kalibrierkonfiguration.
- Distanzstücke 19,9 / 39,8 / 59,7 mm (Profile mit Messschieber gemessen, **keine kalibrierten Endmaße**): die Sollwerte tragen selbst eine Unsicherheit von einigen hundertstel Millimetern.
- **Tiefe** `r_001..r_040`: 4 Läufe à 10 Bilder (ohne / 19,9 / 39,8 / 59,7 mm). Abstand = |n·t| (Kamera zur Brettebene). Schritte relativ zur Lage 19,9 mm; Maßstabsfehler = Gerade durch den Ursprung (Bezug 19,9 mm).
  **Lauf 0 (ohne Distanzstück) verworfen**, `verworfen = 1` in der CSV: Abstand 16,98 mm statt 19,9 mm unter dem Lauf 19,9 (konstanter Versatz 2,9 mm, also kein Maßstabsfehler), Brett 1,4° geneigt (sonst ≤ 0,14°), Abstandsstreuung 125 µm statt ~10 µm; das Brett lag nicht ruhig/plan auf.
- **Seitlich** `r_041..r_087`: Zuordnung der Lagen aus den Abständen (Tabelle `LAGEN` in `extrahieren_kalibrierung.py`): x-Reihe 59,7 → 39,8 → 19,9 → Mutter (`r_041`, `042–051`, `052–054`, `055–064`), y-Reihe Mutter → 19,9 → 39,8 → 59,7 → Mutter (`065–068`, `069–074`, `075–076`, `077`, `078–087`).
  Sollwert der Mutter-Lage −2,25 mm (Messschieber). Ausgewertet wird die Lage der Brettmitte entlang der mittleren Brettachse der Reihe (Kamera steht, das Brett rutschte beim Wechsel bis 19 mm quer, daher nicht Kamera-x/y).
  Schritte = Differenz der Lagenmittel; Maßstabsfehler = Steigung der Geraden (Lagenmittel gegen Soll, freier Achsenabschnitt) − 1; Rest = RMS der Lagenmittel zur Geraden. Die Rückfahrt der y-Reihe zur Mutter geht in die Gerade, nicht in die Schrittdarstellung ein.
  **Randbild: `r_077`** (einzelne Lage 59,7 mm der y-Reihe, 50 statt 60 Ecken, nach 19 mm Querrutschen); in der Abbildung als offenes Quadrat.
- Das Ergebnis stimmt mit der früheren Auswertung überein (Tiefe 19,954 / 39,792 mm, md: 19,955 / 39,796; x-Schritte 20,028 / 19,833 / 22,151 mm; y-Schritte 22,216 / 19,985 / 20,208 mm; Maßstab x +0,056 %, y +0,65 %; Rest 0,043 / 0,065 mm).
  Der Tiefenmaßstab ist +0,04 % (md: +0,05 %), weil hier das Brett mit getrenntem y-Maßstab gerechnet ist (md: ein Maßstab).

**Nicht umgesetzt: Vergleich mit der Werks-Intrinsik der D415.** Im Datenbestand steht für 1920x1080 nur `fx 1369,8, Verzeichnung 0` in der Auswertung (md); die vollständige Werks-Matrix (fy, cx, cy) liegt nicht in den Rohdaten (nur die Werks-Matrix für 640x480 in `04_.../intrinsik_ergebnis.md`). Ohne die vollständige Matrix wird nichts erfunden; der Vergleich entfällt.

## Extrinsik

### Höhe der Distanzstücke in Roboterbasis (`extrinsik.pdf`)
`r_001..r_040`: z der Brettmitte in Roboterbasis = Roboterpose (`client.actual.flangeInBase`) · Hand-Auge (`pi.hand_eye.content.poseFlangeCam`) · Brettpose. Messwerte 19,345 / 39,426 / 59,095 mm gegen Soll 19,9 / 39,8 / 59,7 (entspricht dem Nachtrag der md: 19,35 / 39,43 / 59,10).
Enthält Hand-Auge, Roboter, Intrinsik und die Distanzstück-Maße; die Streuung je Lage ist ≤ 6 µm, die Abweichung (−0,37 bis −0,60 mm) ist also systematisch. Lauf 0 steht in der CSV (z = 1,0 mm, verworfen).

### Drehtest um die optische Achse (`drehtest.pdf`)
Reihen `02_use_case_reihen/rwg_branch/reihe_900`, `902`, `904`, je 12 Versuche, Schema `wsc.optical-axis-test/1`.
Die Auswertung des Frontends/Systems für diesen Test wurde in `webskillcomposition` und im ADP-Repo (Stand `3165885`, `doc/`) **nicht gefunden**; die Methode ist daher die Idee des Tests:
Die Kamera dreht sich um ihre optische Achse. Mit idealem Hand-Auge X bleibt das Zielblatt `T_Basis_Blatt = T_Basis_Flansch · X · T_Kamera_Blatt` für jeden Winkel am selben Ort.

- `T_Basis_Flansch` = `client.reachedFlangeInBase`, X = `pi.hand_eye.content.poseFlangeCam`.
- `T_Kamera_Blatt`: `cv2.solvePnP` (IPPE + LM) auf den **rohen Eckpixeln der Blattmarker 0–3** (`messung.zwischenwerte.marker.*.eckenRohPx`, vorher mit `tagloc.lens` entzerrt), Blattgeometrie aus `use_case_eval.target` (20 mm, Mittelpunkte ±45 mm), wie `use_case_eval.measure`; ohne die dortige Kantenverfeinerung (braucht das Bild).
- Abweichung der Blattmitte vom Mittel über alle Winkel, in der Ebene senkrecht zur optischen Achse (Kamera-x/y der Referenz in Basis, `client.referenceCameraInBase`). Der **Radius** ist der einer algebraischen Kreisanpassung (Kåsa) an die 12 Punkte; er entspricht dem seitlichen Fehler von X (Versatz plus Kippen · Abstand).
  **Kippen** = Kreisradius der in dieselbe Ebene projizierten Blattnormale, in Grad (Kegelhalbwinkel).
- Arbeitsabstand = Höhe der Kamera über dem Blatt |n·t| (Mittel der 12 Versuche): 902: 222,7 mm, 900: 347,6 mm, 904: 533,9 mm (Abstand entlang der Achse 223,1 / 347,8 / 535,3 mm). Kamera in 904 nahe z = 0 der Basis, Blatt tiefer.
- Ergebnis (Radius / Kippen): 222,7 mm: 1,53 mm / 0,49°; 347,6 mm: 0,62 mm / 0,61°; 533,9 mm: 1,30 mm / 0,57°. Kein monotoner Zusammenhang mit dem Abstand.
- Grenzen: Der Kreis ist nur grob erfüllt (RMS-Rest 0,10 / 0,41 / 0,39 mm); das Rauschen der Blattpose (4 Marker à 20 mm, Pixel-Ecken) geht direkt ein. Die Drehachse ist die der Referenzpose, nicht die wahre Kameraachse.

Nicht verwendet: Höhentest `03_messkette/hoehentest` (alte Kalibrierung `cam_flange@2026-09-23`).
