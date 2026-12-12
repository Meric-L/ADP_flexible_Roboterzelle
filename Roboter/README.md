# Roboter: Wiederholgenauigkeit (ISO 9283) über die Kamerapose

Streuung der Pose bei wiederholter Anfahrt derselben Pose P, gemessen mit der Handkamera (ChArUco-Brett, Homographie
Bild → Brettebene, **ohne** Kalibrierung, da nur die Streuung zählt) und zum Vergleich über die vom Roboter gemeldete
Flanschpose (`client.actual.flangeInBase`). RP = l̄ + 3·S_l (l̄ Mittel, S_l Stichproben-Std mit ddof=1 der Abstände zum Schwerpunkt).
Methode und Regeln gespiegelt aus `ADP_flexible_Roboterzelle`, Branch `roboter-wiederholgenauigkeit`, Commit `e9e3736`:
`tools/wiederholgenauigkeit/bericht.py` (Lauftrennung, Bildfilter, Burst-Mittel) und `src/repeatability_eval/metrics.py` (`repeatability`).
Die Kennzahlen stimmen mit `auswertung_bisher/roboter_wiederholgenauigkeit.json` überein (z. B. Auto 249,8 / 160,2 µm, Rauschen 9,1 / 6,8 µm).

## Kette

```
python3 Roboter/extrahieren_roboter.py                  # --daten, Standard ~/ADP/messdaten
~/ADP/ADP_flexible_Roboterzelle/.venv/bin/python Roboter/plot_roboter.py
~/ADP/ADP_flexible_Roboterzelle/.venv/bin/python Roboter/tabelle_roboter.py
```

`extrahieren_roboter.py` → `csv/roboter_bilder.csv` (alle gelesenen Bilder, Spalte `verwendet`/`grund`) und `csv/roboter_quellen.csv` (sha256);
`roboter_kern.py` (Kennzahlen aus der CSV) → `plot_roboter.py` (`abbildungen/wiederholgenauigkeit.pdf`) und `tabelle_roboter.py` (`tabellen/roboter_kennwerte.tex`).

## Daten

Rohdaten `01_roboter_wiederholgenauigkeit/rohdaten/` (relativ zu `~/ADP/messdaten`), 640×480, ChArUco 11×7, Feld 25 mm, Burst 3, Geschwindigkeit 0,15.

| Serie | Ordner | Bilder / Zyklen |
|---|---|---|
| Rauschen (Roboter still) | `2026-11-09_160215/02_rauschen`, nur Lauf 1 | 27 Bilder (Lauf 2 mit 4 Bildern liegt nach einer Fahrt und bleibt wie im Bericht draußen) |
| Wiederholgenauigkeit (V → P) | `2026-11-09_160215/03_zyklen_auto` | 97 von 99 Bildern → **34 Zyklen in 4 Läufen** (nicht 30) |
| Rückkehr (Hand geführt) | `2026-11-09_163746/04_zyklen_hand` | 83 von 84 Bildern → 29 Zyklen |

## Annahmen und Regeln

- Gültiges Bild: Messung ok, 60 Ecken, `settled`, nicht `movedDuringCapture`, Flansch ≤ 5 mm von P. Zyklus = Burst-Mittel der gültigen Bilder.
  Ausgeschlossen: Auto `a_048`, `a_049` (nur 56 Ecken), Hand `h_044` (Roboter in Bewegung).
- Läufe trennt die Regel „`cycle` wird kleiner als beim vorigen Bild“. Die 34 Auto-Zyklen sind alle vier Läufe gepoolt wie im Bericht (`autoGesamt`);
  zwischen den Läufen liegt ein Versatz bis 171 µm (Kamera) bzw. 128 µm (Flansch), er steckt in der RP (ohne ihn: 195 / 104 µm statt 250 / 160 µm).
  Berechnet in `roboter_kern.lauf_versatz`, ausgegeben von `tabelle_roboter.py` (Konsole und `tabellen/roboter_laufversatz.csv`).
  Vermutete Ursache: Bolzenbremse greift bei Verbindungsabbruch, beim Lösen bewegt sich jede Achse etwas (FR3 Product Manual R02210 1.5, Abschn. 4.8).
- Hand: Im Messdatenordner fehlen schon die 12 Bilder, bei denen der Roboter nicht an P war (h_002–006, h_045–048, h_091–093). Die Regel
  „Flansch ≤ 5 mm von P“ würde sie ebenfalls ausschließen; im vorliegenden Satz greift sie daher bei keinem Bild mehr.
- Kamera: x/y in der **Brettebene** (`centerOnBoardMm`, Maßstab aus der Homographie, 2D-RP). Flansch: x/y/z in der **Roboterbasis**, RP 3D.
  Beide Achsensysteme sind verschieden gedreht; im Plot ist jeweils nur die Abweichung vom eigenen Mittel dargestellt, das reicht für einen
  Streuungsvergleich. Der Flansch-Kreis zeigt die 3D-RP, die Punkte nur x/y. Messunsicherheit der Kette (Rauschen) ≈ 9 µm, 3,7 % der Kamera-RP (gültig ≤ 20 %).
- z/Kippen werden von der Kamera nicht getrennt bestimmt (z nur als Maßstab, Kippung als seitlicher Versatz).
- Datenblatt: Franka FR3 Wiederholgenauigkeit ±0,1 mm (Datenblatt R02212), nur als Literaturzeile in der Tabelle.

## Lesehilfe zur Abbildung und Einordnung

- Die gestrichelten Kreise sind die RP-Kreise nach ISO 9283: Radius = mittlerer Abstand der Zyklen zu ihrem Schwerpunkt + 3 × Standardabweichung dieser Abstände
  (l̄ + 3·S_l, **kein** 2σ-Kreis). Der Flansch-Kreis ist die 3D-RP, die Punkte zeigen nur x/y.
- Die Abbildung hat zwei Teilbilder: (a) gleiche Vorpose (Auto-Zyklen, µm), (b) Rückkehr aus verschiedenen Punkten (Hand-Zyklen, 29 Zyklen, mm, eigener
  Achsenmaßstab; RP Kamera ≈ 3,3 mm, Flansch ≈ 1,4 mm). (b) liest `csv/roboter_rueckkehr.csv` (Abweichung vom eigenen Mittel je Zyklus, RP-Radien), geschrieben von `extrahieren_roboter.py`.
- Beide Tests fahren P über Gelenkziele an (`client.target.joints` = eingelernte Gelenkwinkel). Sie zeigen daher die Wiederholgenauigkeit auf Gelenkebene
  ((a) unidirektional, (b) aus verschiedenen Richtungen), **nicht** den kinematischen Modellfehler.
- Grund für die 4 Läufe und die entfernten Bilder: Die Verbindung zum Roboter brach wiederholt ab und musste neu aufgebaut werden. Die Läufe werden
  bewusst gepoolt. Die fehlerhaften Bilder (Roboter nicht an P) bleiben entfernt.

## Warum nur 14 Ecken im früheren Bericht (Hand-Session)

Die Standardauswertung `repeatability_eval` nimmt ohne Rauschserie als Basis nur Ecken, die in ≥ 90 % **aller** Bilder erkannt wurden
(`ergebnis.json` der Session: `basisRegel`, 14 Ecken-IDs 4–9, 14–19, 25, 26). In der damaligen Session mit 96 Bildern gab es 9 Bilder ohne
jede Ecke (Roboter fern vom Brett) und weitere mit nur teilweise sichtbarem Brett (Fahrten aus dem Handführen); das zog die gemeinsame Menge auf 14
zusammen. Im bereinigten Datensatz (84 Bilder) erkennt dieselbe Detektion in allen Bildern alle 60 Ecken (nachgeprüft), die 14 sind also ein Artefakt
der unbereinigten Bilder. Die 3 Teilsicht-Bilder sind aus den Daten nicht mehr belegbar (Schluss aus dem Ergebnis: 9 Bilder mit 0 von 14, 87 mit 14).
Dieses Verfahren verwendet stattdessen die Live-Ecken (`nCorners` = 60) und die Sollzahl 60.

## Beschriftungsvorschlag (LaTeX)

„Abweichung der Zyklusmittel ($n=34$, Burst aus je drei Bildern) vom Mittelwert, Draufsicht: Kamera in der Brettebene, Flansch in der Roboterbasis
(jeweils eigenes Mittel als Ursprung). Gestrichelt: Wiederholgenauigkeit RP nach ISO 9283.“

## Kinematik-Test (Brett fest, 5 Gelenkstellungen)

**Nicht in der Ausarbeitung verwendet (28.11.2026):** Versuch nicht sauber ausgeführt. Der Greifer hielt ein festgeschraubtes Item-Profil und ist dabei verrutscht (gemeldete Flanschlage 6–10 mm verschieden); die Einspannung kann elastische Verformungen erzeugen, die die Gelenkwinkel nicht zeigen. Skripte bleiben für eine Wiederholung (Roboter frei, gleiche Flanschpose mit verschiedenen Ellbogenstellungen).


Die Handkamera sieht dasselbe feste ChArUco-Brett aus 5 sehr verschiedenen Gelenkstellungen (je 10 Bilder, 1920×1080, 50 Bilder).
Das Brett bewegt sich nicht, seine Lage in der Roboterbasis müsste also für alle Stellungen gleich sein. Abweichungen zeigen den
stellungsabhängigen Fehler von Roboterkinematik und Hand-Auge-Kalibrierung zusammen (die Intrinsik geht über die Brettpose ein).

```
python3 Roboter/extrahieren_kinematik.py        # --daten, --adp-src
~/ADP/ADP_flexible_Roboterzelle/.venv/bin/python Roboter/plot_kinematik.py
~/ADP/ADP_flexible_Roboterzelle/.venv/bin/python Roboter/tabelle_kinematik.py
```

Rohdaten `01_roboter_wiederholgenauigkeit/rohdaten/2026-11-26_120133_kinematik/02_rauschen` (`r_021`–`r_070`; Stellung k = `r_(21+10(k-1))`…`r_(30+10(k-1))`).
CSV: `csv/kinematik_bilder.csv` (je Bild), `csv/kinematik_stellungen.csv` (Grundlage von `abbildungen/kinematik.pdf` und `tabellen/kinematik.tex`), `csv/kinematik_quellen.csv` (sha256).

Annahmen:
- Systemcode: eingefrorene Kopie `Kalibrierung/systemcode_3165885/src` (`tagloc`); Brett wie in `Kalibrierung/extrahieren_kalibrierung.py`
  (gemessener Maßstab 274,8 mm / 11 in x, 174,7 mm / 7 in y, Marker/Feld 0,0185/0,025, `DICT_5X5_100`; `detect_board`, Entzerrung, IPPE + LM).
  `T_Basis_Brett = flangeInBase · poseFlangeCam · T_Kamera_Brett`; Intrinsik und Hand-Auge aus der JSON des Bildes,
  Kalibrier-ID `cam_flange@2026-11-10T10:41:51Z-offline` in jedem Bild geprüft.
- Brettlage = Brettmitte (Mitte des 11×7-Rasters) in der Roboterbasis; Rotation = SVD-Mittel der 10 Brettrotationen. Stellung 1 (zeitlich erste) ist die Referenz.
- Stellungen werden nach Gelenkwinkeln getrennt (Änderung > 0,05 rad zum vorigen Bild); es ergeben sich genau 5 mal 10 Bilder.
- Streuung = RMS des 3D-Abstands der 10 Brettmitten zu ihrem Mittel (µm). Rotationsdifferenz = Winkel der Relativdrehung der Mittelrotationen zur Stellung 1.
- Der Maßstabsfehler des Bretts (Messschieber/Lineal) wirkt hauptsächlich über die Tiefe und ist in allen Stellungen ähnlich; die Abweichungen zwischen Stellungen sind davon wenig betroffen.
- Reine Ablesung der Brettlage aus Bildern: Abweichungen enthalten auch Detektions- und Intrinsikfehler (andere Bildregion/Entfernung je Stellung).
