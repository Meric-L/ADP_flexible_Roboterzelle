# Reihe 11: gemessene Modullage (Teil 1 der Use-Case-Auswertung)

Rohdaten: `~/ADP/messdaten/02_use_case_reihen/main_use-case/reihe_011/` (7 Posenordner, README dort). Hier nur die vom System
gemessene Lage von Tisch und Roboterbasis, nicht der Ablagefehler.

Kette: `extrahieren_reihe11.py` -> `csv/reihe11_lage.csv`, `csv/reihe11_quellen.csv` -> `plot_reihe11.py` -> `abbildungen/modullage.pdf`,
`tabellen/modullage.tex`, `tabellen/modullage_kennzahlen.csv`.

## Posen-Nummern (zeitlich, in Plot und Tabelle gleich)
1 = `r10_pose1_neu_v065-074` (26.11.), 2 = `r10_pose1_180grad_v075-086` (26.11.), 3 = `pose1_v001-010`, 4 = `pose2_v011-020`,
5 = `pose3_v021-030`, 6 = `pose4_v031-040`, 7 = `pose5_v041-050` (27.11.). Die Angaben unten zu "Pose 1/2/4/5 ..." in der
alten Zaehlung entsprechen: R10-1 = 1, R10-1 180 Grad = 2, Pose 1 = 3, Pose 2 = 4, Pose 3 = 5, Pose 4 = 6, Pose 5 = 7.

## Annahmen und Regeln
- **Hauptgroesse = Tischlage relativ zur Roboterbasis:** `T_Basis_Tisch = inv(baseInWorld) * table.pose` (x, y in mm, Yaw in Grad, beides aus derselben
  Versuchs-JSON; CSV-Spalten `rel_x_m`, `rel_y_m`, `rel_yaw_deg`). Fuer die Ablage zaehlt nur diese Relativlage: In Layer 2 steckt in der Welt-Tischpose die
  Verankerung der Basis, die sich zwischen Layer-2-Laeufen aendert, bei der Ablage aber herausfaellt; in Layer 1 stammen Tisch und Basis aus demselben Scan und
  heben sich teilweise auf (Korrelation 0,67). Plot und Tabelle zeigen die Streuung dieser Basis-KS-Lage. Die Weltrahmen-Streuung (`wsx*`, `wsy*`, `wsw*`)
  steht nur in `modullage_kennzahlen.csv`; die Korrelationstabelle (Tisch/Basis) bleibt im Weltrahmen.
- **Pose 3 geteilt (3a/3b):** Tisch nach Versuch 8 beim Ausmessen angestossen (ca. 10 mm, 2,5 Grad; Angabe des Anwenders vom 28.11.2026), Versuche 9-10
  (Dateien `versuch_010`, `versuch_009`, gespeichert nach 11:20:48) als eigene Tischlage 3b, Versuche 6-8 als 3a. Ablagefehler aller fuenf Versuche unveraendert
  7,2-7,4 mm. Layer 1 (Versuche 1-5) liegt vor dem Anstossen und gehoert zu 3a; 3b hat keine Layer-1-Werte. Rohwerte unveraendert; getrennte Balken 3a/3b.
- Felder: Tischlage `client.table.pose` (x, y [m], Yaw aus Quaternion), Basis `client.baseInWorld`, Layer aus `client.table.precision`
  (`coarse` = Layer 1, `precise` = Layer 2). Weltkoordinaten (Auswertung in Basis-KS, siehe oben).
- Versuch 41 ausgeklammert (siehe README der Rohdaten). Laserdateien nicht verwendet. Pose 7 Layer 1 hat daher nur 4 Versuche.
- **Verschiedene Messungen:** Je Pose und Layer gilt ein Versuch nur dann als neue Messung, wenn sein Schluessel nicht schon in einem zeitlich
  frueheren Versuch derselben Pose und Layers vorkam. Schluessel Layer 2 = Tischpose (x, y, Quaternion), Layer 1 = Tischpose und Basispose,
  jeweils bitgleich. Bitgleiche Lagen sind eine wiederverwendete Messung (der Zeitstempel des Fotos `frame_timestamp` ist trotzdem verschieden,
  er gehoert zum Handkamera-Foto, nicht zur Tischmessung). Die Streuung wird nur ueber verschiedene Messungen gebildet (Spalte `neue_messung`).
  Ergebnis: Layer 2 Pose 4 (pose2): Versuche 17/18 identisch (4 verschiedene); Layer 1 Pose 6 (pose4): 32/33 (4), Pose 7 (pose5): 43/44 (3). Alle anderen Versuche sind
  verschieden (teils nur im 5. Nachkommastellen-Bereich, z. B. Pose 4 Layer 2: 37/38/39, die als verschieden zaehlen).
- Pose 1: Datei `versuch_009.json` traegt die Versuchsnummer 11; sortiert wird nach `gespeichert`. Die Versuche 9 und 10 liegen in Tisch/Basis
  abseits von 6-8 und erzeugen die grosse Layer-2-Streuung dieser Pose.
- **Ausschluss "Basis ohne eigenen Scan":** Layer-1-Versuch, dessen `baseInWorld` bitgleich mit dem des zeitlich vorangehenden Layer-2-Versuchs ist
  (ordnerübergreifend), wird ausgeschlossen (Nutzerentscheidung 28.11.2026). Trifft nur Versuch 75 (Pose 2, Layer 1; Basis 744,4/808,5 mm, 89,07 Grad wie
  im Lauf davor): Tisch relativ zur Basis ca. 45 mm daneben, Ablagefehler 31,1 mm statt 17-19 mm. Pose 2 Layer 1 hat daher 4 Versuche. Rohdaten unveraendert.
- sigma = Stichproben-Standardabweichung (ddof=1). Yaw-Abweichungen werden um das zirkulaere Mittel gewickelt (Pose 2 liegt bei 179 Grad).
- Korrelation Tisch/Basis: Pearson je Komponente (x, y, Yaw) ueber die Abweichungen vom Posenmittel, nur Layer 1 (gleiches Deckenkamerabild).
  Je Pose nur 3 bis 5 Werte, daher nur Tendenz. Zeile "gesamt" poolt die mittelwertfreien Abweichungen aller Posen (n = 31).
- **Hebel:** Platzierpunkt (Tischmitte, `place.source = centre`) aus `plan.placeInBase` ueber die Basispose in Weltkoordinaten, Abstand zum
  gemessenen Tisch-Ursprung, 378,7 mm (in allen Versuchen gleich). Yaw-Wirkung auf den Platzierpunkt = sigma_Yaw (rad) * Hebel, Spalte `sw_mm*`
  in `modullage_kennzahlen.csv`. Annahme: Tisch-Ursprung = Ursprung der Tischpose; Platzierpunkt liegt in der Tischebene.
- Abbildung: (a) radiale Streuung sqrt(sigma_x^2 + sigma_y^2) der Tischposition im Basis-KS, (b) sigma des Tisch-Yaw im Basis-KS; Posen 1, 2, 3a, 3b, 4-7; lineare Achse.

## Teil 2: Ablagefehler im Blatt-KS (`ablage.pdf`, `drehung.pdf`, `tabellen/ablage.tex`) und Raumskizze (`raumskizze.pdf`)
Kette: `extrahieren_reihe11.py` -> `csv/reihe11_ablage.csv` (dx/dy/dtheta/r aus `messung.*`), `csv/reihe11_raum.csv`, `csv/reihe11_quellen.csv`; `auswerten_iso9283.py` liest `csv/reihe11_ablage.csv` -> `csv/reihe11_iso9283.csv`; `plot_ablage.py` liest beide CSVs.
- Ablagefehler dx/dy liegen im Blatt-KS (Zielblatt auf dem Tisch), nicht gedreht; x und y immer getrennt. Es gehen alle verwendeten Versuche ein (nicht nur
  "neue Messungen" wie bei der Modullage, denn jede Ablage ist eine eigene Realisierung). Gleiche Ausschluesse wie Modullage (Versuch 41, Versuch 75 ueber die Regel).
  Pose 3 = 3a/3b wie bei der Modullage; Layer-1-Versuche von Pose 3 gehoeren zu 3a, 3b hat nur Layer 2.
- **Posen 1 und 2 (26.11.) = 180-Grad-Test:** gleiche Tischposition, Tisch um 180 Grad gedreht; in der Tabelle mit `*` markiert.
- Kennzahlen (ISO 5725, je Achse): Richtigkeit = Mittel mit 95-%-KI (t-Verteilung, Halbbreite t*s/sqrt(n)); Praezision = Stichproben-Std (ddof=1);
  Genauigkeit = RMS zum Soll 0. Zeile "gesamt": Mittel/RMS ueber alle Einzelversuche des Layers (KI mit n-1 Freiheitsgraden, Posen-Cluster nicht beruecksichtigt);
  Praezision = gepoolte Std innerhalb der Posen. Bei n = 2 bis 3 ist das KI sehr breit/unsicher.
- **WF3 und FF9 als Kreis nach ISO 9283 (Entscheidung Meric 21.12.2026, ersetzt den 95-%-Radius):** je Pose und Layer
  AP = Abstand des Mittelpunkts der Ablagen vom Soll, RP = l̄ + 3 S_l mit l = Abstand jeder Ablage vom Mittelpunkt ihrer Pose
  (ddof=1). WF3 erfuellt, wenn AP + RP <= 5 mm, FF9 bei <= 10 mm. RP zusaetzlich gepoolt ueber alle gewerteten Posen.
  Abweichung von der Norm: 4-5 statt 30 Zyklen je Pose (3b Layer 2 nur 2).
- **Pose 4 nicht gewertet (Ausreisser, Entscheidung Meric 21.12.2026):** Gelenk 3 lag laut Planung genau auf seiner Grenze, der
  Roboter blieb etwa 2 Grad davor stehen und meldete die Fahrt als beendet (Thesis Kap. 5, Ursachen, "Gelenkgrenzen"). Pose 4
  bleibt in CSV und Tabelle (markiert), geht aber nicht in "gesamt" und die Bewertung ein.
  Ergebnis `csv/reihe11_iso9283.csv` (ohne Pose 4): Layer 1 RP gepoolt 4,5 mm, AP 3,6-17,8 mm, AP+RP max 23,5 mm, WF3 0/6,
  FF9 1/6, 4/28 im Kreis; Layer 2 RP gepoolt 2,5 mm, AP 1,1-7,4 mm, AP+RP max 7,6 mm, WF3 3/7 (Posen 2, 6, 7), FF9 7/7, 21/30 im Kreis.
  Pose 6 Layer 2 liegt mit AP+RP = 4,99 mm knapp unter 5 mm (RP von einer einzelnen Ablage bestimmt).
- Fruehere Auswertung (bis 21.12.2026): 95-%-Radius, empirisch und Monte Carlo (`auswerten_r95.py`, im Git-Verlauf).
- Referenz +-5 mm in `ablage.pdf` (gestrichelt, grau) gilt je Achse und dient nur der Orientierung; das Kriterium ist radial (siehe oben). Das KI ist je Pose und Layer eigene Stichprobe, keine Aussage ueber Pose-zu-Pose-Variation.
- Raumskizze: Welt-Tags aus `Rauschen/systemcode_3165885/config/tagmap.json` (Soll-Lagen, 200 mm), Deckenkamera = Mittel der Loesung "joint" ueber alle
  Laeufe/Ecken in `Rauschen/csv/kamerapose_layer1.csv` (x, y), Roboter = Mittel `baseInWorld` aller Layer-2-Versuche (x, y). Tischumriss: Tischplatte 700 x 350 mm aus
  `client.place.measurement.size` (Katalogmodul `module-MOD-8`), Tisch-Ursprung = Ecke (der Platzierpunkt liegt bei ca. (340, 167) mm im Tisch-KS, d. h. nahe der Mitte
  der Platte, Differenz ca. 10 mm); gelegt nach Mittel der Layer-2-Tischpose (x, y, zirkulaeres Mittel Yaw). Pose 3b ist nicht gezeichnet (Tisch ca. 10 mm / 2,5 Grad
  gegen 3a verschoben, nur Layer 2); gezeichnet ist 3a. Posen 1/2 und 6/7 ueberlappen sich real, daher versetzt beschriftet. Die Quellen-CSV enthaelt zusaetzlich
  die beiden Repo-Dateien (Praefix `[Repo]`).

## Einzelablagen je Tischort und Systematik (`ablage_posen.pdf`, `ablage_posen_layer2.pdf`, `ablage_systematik.pdf`)
Kette: `csv/reihe11_ablage.csv` (jetzt mit Spalte `rel_yaw_deg`) -> `plot_ablage_posen.py`. Keine Statistik in den Posen-Plots, nur Einzelversuche (gleiche Ausschluesse: 41, 75).
- `ablage_posen.pdf`: Draufsicht Blatt-KS (dx rechts, dy oben), je Tischort ein Panel mit gleichen Achsen (+-28 mm), Kreise 3 mm (A3) und 10 mm (Greiferlimit), Kreuz = Soll;
  Layer 1 gruen, Layer 2 gelb; Kreis/Dreieck = erste/zweite Pose im Panel (1/2, 3a/3b, 6/7). `ablage_posen_layer2.pdf`: nur Layer 2, Achsen +-12 mm.
- `ablage_systematik.pdf`: alle Layer-2-Ablagen, (a) Blatt-KS wie gemessen, (b) in das Roboter-Basis-KS gedreht: (dx, dy) erst Blatt -> Tisch (180 Grad), dann um `rel_yaw_deg` (Yaw von inv(baseInWorld)*Tischpose) gedreht. Je Pose Farbe und Marker, grosser Marker = Posenmittel.
- **Blatt-KS gegen Tisch-KS (gemessen):** Das Blatt-KS ist gegen das Tisch-KS um 180 Grad um z gedreht. Gemessen aus den Layer-2-Kontrollfotos: Gierwinkel der Kamera-x-Achse im Blatt-KS (solvePnP auf den Blattmarkern) minus Gierwinkel derselben Achse im Tisch-KS (gemeldete Flanschpose * Hand-Auge-X * inverse Tischpose) = 179,8 bis 180,0 Grad in allen Layer-2-Versuchen (Versuch 41 ausgeschlossen). Ein Vektor v im Blatt-KS ist im Tisch-KS -v (`BLATT_IN_TISCH_GRAD` in `plot_ablage_posen.py`). Die fruehere Annahme Blatt-KS = Tisch-KS war falsch; betroffen waren Basisrichtungen und Teil (b) von `ablage_systematik.pdf`. Die Ablagefehler dx/dy selbst (Blatt-KS) sind davon nicht betroffen.
- **Basisrichtungen (neu):** `csv/reihe11_ablage.csv` enthaelt je Versuch `tisch_yaw_deg`, `basis_x/y_mm` (`baseInWorld`), `ziel_x/y_mm` (Ablagemittelpunkt = `plan.placeInBase` ueber `baseInWorld` in Welt, wie beim Hebel) und `tag_x/y_mm` (Modul-Tag 3 des Tisches aus `client.tagPositions`, vom System gemessene Weltposition; Layer 2 `precise`, Layer 1 `coarse`, je Versuch der eigene Wert). Welt-Richtungen werden um `-tisch_yaw_deg` ins Tisch-KS und von dort um 180 Grad ins Blatt-KS gedreht (gemessen, s. o.), Mittel der Einheitsrichtungen je Pose.
  In `ablage_posen*.pdf` gehen von jedem Soll-Kreuz zwei Strahlen aus: durchgezogen dunkelgrau Richtung Ablagepunkt -> Roboterbasis, gestrichelt blau Richtung Tag -> Roboterbasis (Richtungen aus den Layer-2-Versuchen; Basis und Tag liegen ausserhalb des Ausschnitts). Zweite Pose im Panel: gepunktet und heller. `raumskizze.pdf`: reale Linien in Weltkoordinaten (Mittel Layer 2) von Ablagepunkt (Kreuz) bzw. Tag-3-Mitte (Quadrat) zur Roboterbasis; neue Zeilen `ablageziel`/`modultag` in `csv/reihe11_raum.csv` (Pose 3b nicht gezeichnet).
- **Drehung:** In `ablage_posen*.pdf` zeigt ein 3-mm-Strich durch jede Ablage die Drehung `dtheta_deg`, 10-fach ueberhoeht (0 Grad = waagerecht entlang Blatt-x); Vorzeichen: positiv = gegen den Uhrzeigersinn (Annahme, Vorzeichenkonvention der Blattmessung nicht eigens geprueft).
- **Fehler gegen Basisrichtung** (Terminalausgabe von `plot_ablage_posen.py`): mittlerer Fehlervektor (dx, dy) je Pose gegen u = Richtung Ablagepunkt -> Basis. Winkel = Winkel von u zum Fehler (Grad, + = gegen den Uhrzeigersinn, 0 = zur Basis hin, 180 = von der Basis weg); radial = -e.u (+ = von der Basis weg), tangential = u x e (+ = links von u), in mm.
  Layer 2 (Winkel; radial; tangential): 1: 105; 1,4; 5,0 | 2: -159; 1,1; -0,4 | 3a: 101; 1,4; 7,2 | 3b: 95; 0,6; 7,3 | 4: -76; -2,7; -10,3 | 5: -158; 3,8; -1,6 | 6: 47; -0,8; 0,8 | 7: -20; -2,7; -1,0.
  Layer 1: 1: -113; 5,5; -13,0 | 2: -104; 4,3; -17,3 | 3a: -130; 10,9; -13,1 | 4: -76; -5,3; -21,7 | 5: -7; -3,6; -0,4 | 6: 171; 10,9; 1,8 | 7: -149; 9,6; -5,8.
  Befund: Die Fehler liegen nicht systematisch in Basisrichtung; in Layer 2 dominiert meist die tangentiale Komponente (Posen 1, 3a, 3b, 4), radial nur 0,6 bis 3,8 mm. Layer 1 zeigt bei 6, 7, 3a eine radiale Tendenz von der Basis weg (ca. 10 mm), sonst tangential.
  Mittlere Drehung dtheta (Grad) Layer 1 / Layer 2: 1: -1,42/-0,72 | 2: -2,45/-0,88 | 3a: -1,37/-1,46 | 3b: -/-1,06 | 4: -2,98/-1,38 | 5: -1,56/-1,15 | 6: -1,19/-0,04 | 7: -2,03/-0,91.

## Ausfuehren
```
python3 Reihe11/extrahieren_reihe11.py
python3 Reihe11/auswerten_iso9283.py
python3 Reihe11/plot_reihe11.py
python3 Reihe11/plot_ablage.py
python3 Reihe11/plot_ablage_posen.py
```

## Zerlegung des Layer-2-Ablagefehlers (`zerlegung.pdf`)
Kette: `extrahieren_zerlegung.py` -> `csv/reihe11_zerlegung.csv`, `csv/reihe11_zerlegung_quellen.csv` -> `plot_zerlegung.py` -> `abbildungen/zerlegung.pdf`.
Je Pose wird der Ablagefehler e in eine Lokalisierungskomponente L und eine Ausfuehrungskomponente A zerlegt (e = L + A), alles im Blatt-KS in mm.
- Nur Layer-2-Versuche (`table.precision == "precise"`), `messung.ok`, Versuch 41 ausgeklammert (35 Versuche). Posen: `r10_pose1_neu` = 1, `r10_pose1_180grad` = 2,
  `pose1_v001-010` = 3a (Versuche 9 und 10 = 3b), `pose2` = 4, `pose3` = 5, `pose4` = 6, `pose5` = 7. Versuchsnummer = Dateinummer.
- **C:** Kamerazentrum ueber dem Blatt aus solvePnP (IPPE + LM) auf den Blattmarkern des Kontrollfotos, mit der Kalibrierung aus der Versuchs-JSON
  (gleicher Detektor wie die Auswertung: Systemcode `use_case_eval`/`tagloc`, `Kalibrierung/systemcode_3165885`).
- **dcam:** Ist- minus Soll-Kameraposition am Fotoschritt: gemeldete Flanschpose `client.actual.flangeInBase` gegen den Routenschritt mit `role = photo`
  (`flangeInBase`), jeweils mal Hand-Auge `client.poseFlangeCam`; Differenz in x, y ins Blatt-KS gedreht. Das Blatt-KS ist das Tisch-KS um 180 Grad um z gedreht
  (gemessen, siehe `plot_ablage_posen.py`), daher Basis -> Blatt: Rs = -R(-psi) mit psi = Tisch-Yaw minus Basis-Yaw.
- **L = C - dcam:** wohin das System das Ziel relativ zum realen Blatt gelegt hat (Lokalisierung der Ebene 2 inklusive Hand-Auge und Kinematik am Foto).
  **A = e - L:** Ausfuehrung beim Absetzen inklusive allem, was nach der Referenz der Fotopose kommt.
- Grenze: Die tatsaechlichen Gelenkwinkel beim Absetzen wurden in Reihe 11 nicht protokolliert. A ist daher der Rest e - L, nicht direkt gemessen.
- CSV-Werte auf 3 Nachkommastellen gerundet; Vergleich mit dem Prototyp (ungerundet): maximale Abweichung 0,0005 mm.
- Abbildung: je Pose das Mittel als Vektorkette (Ursprung -> L -> e), Einzelversuche als helle Punkte, 5-mm-Kreis (WF3); gleiche Achsen in allen Panels.
