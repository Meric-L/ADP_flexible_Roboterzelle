# Reihe 10: Ablagefehler Layer 1 gegen Layer 2

Zeigt, ob ein systematischer Ablagefehler vorliegt, und bestimmt Genauigkeit und Präzision der Ablage.
Fehler werden getrennt nach x und y angegeben, immer im Blatt-KS des Zielblatts (Ursprung Zielmitte, x zu 0°, y zu 90°,
Definition in `ADP_flexible_Roboterzelle/src/use_case_eval/target.py`). dx/dy stammen aus `use_case_eval/measure.py` und werden nie gedreht.
Regel: `extrahieren_reihe10.py` macht aus Rohdaten (JSON) CSVs, `plot_reihe10.py` liest nur die CSVs.

## Datenquellen

Ordner `02_use_case_reihen/main_use-case/reihe_010/` (relativ zu `~/ADP/messdaten`):

| Ordner | Pose | Lage | Versuche Layer 1 | Versuche Layer 2 | Datum | Tischursprung (x/y, Yaw) |
|---|---|---|---|---|---|---|
| `pose1_neu_v065-074` | Pose 1 | 0° | 65–69 | 70–74 | 26.11. | 1,47/0,74 m, +90° |
| `pose2_v011-020` | Pose 2 | 0° | 11–15 | 16–20 | 13.11. | 1,29/0,27 m, +62° |
| `pose3_v021-030` | Pose 3 | 0° | 21–25 | 26–30 | 13.11. | 0,42/0,22 m, 0° |
| `pose4_v031-040` | Pose 4 | 0° | 31–35 | 36–40 | 13.11. | −0,12/0,86 m, −61° |
| `pose5_v041-050` | Pose 5 | 0° | 41–45 | 46–50 | 13.11. | −0,11/1,32 m, −87° |
| `pose6_v051-060` | Pose 6 | 0° | 51–55 | 56–60 | 13.11. | 1,18/1,43 m, −91° |
| `pose1_180grad_v075-086` | Pose 1 | 180° | 75, 76, 78–80 | 81, 83–86 | 26.11. | 1,13/1,42 m, −91° |

Nicht verwendet: `pose1_alt_v001-010` (ersetzt durch `pose1_neu_v065-074`), `zusatz_v061-064` (andere Tischlagen).
Die exakte Dateiliste mit Größe und SHA-256 steht in `csv/reihe10_quellen.csv`.

## Ausführen

```
python3 Reihe10/extrahieren_reihe10.py                          # --daten, Standard ~/ADP/messdaten
~/ADP/ADP_flexible_Roboterzelle/.venv/bin/python Reihe10/plot_reihe10.py
```

Das Plotskript braucht matplotlib; das System-python3 hat es nicht. Ohne scipy wird das t-Quantil aus einer Tabelle in `plotstil.py` genommen.
Das Plotskript schreibt `abbildungen/*.pdf` und `tabellen/reihe10_kennzahlen.csv` und gibt die Kennzahlen auf der Konsole aus.

## Kennzahlen (ISO 5725)

Je Pose, Layer und Achse gilt n = 5.

- Richtigkeit μ: Mittel der Fehler (systematischer Fehler), mit 95-%-Konfidenzintervall KI = t(0,975; n−1) · σ/√n.
  Signifikant, wenn |μ| > KI.
- Präzision σ: Standardabweichung (ddof 1).
- Genauigkeit RMS = √(μ² + σ²·(n−1)/n).

Gesamtwert über Posen 1–6 (nur 0°): Mittel der sechs Posenmittel mit KI (t, 5 Freiheitsgrade); σ_innen = √(Mittel der σ²);
σ_zwischen = Standardabweichung der Posenmittel.
Lesart: Ein Gesamtmittel ≠ 0 mit gleichem Vorzeichen in allen Posen deutet auf einen posenunabhängigen systematischen Fehler.
Gilt σ_zwischen ≫ σ_innen/√5, ist der Fehler posenabhängig.

180°-Zerlegung (Pose 1): blattfest = (μ0 + μ180)/2, weltfest = (μ0 − μ180)/2. Das ist eine Näherung, da der Tisch real um ca. 181° gedreht ist.

## Abbildungen (nur PDF, `abbildungen/`)

- `reihe10_streuung_blatt`: Einzelfehler dx/dy je Pose (sechs Panels, beide Layer), Mittelwerte und 2σ-Ellipsen.
- `reihe10_fehler_x_y`: Hauptabbildung. Fehler in x (a) und y (b) je Pose und Gesamtwert, Einzelwerte und Mittel ± KI, Zielband ±3 mm.
- `reihe10_kennzahlen`: Balken für |μ| (mit * bei Signifikanz) und σ je Achse, Posen und Gesamtwert.
- `reihe10_180grad`: Pose 1 in 0° und 180° je Achse und Layer, mit Verbindungslinie der Mittel.
- `reihe10_winkel`: Drehwinkel Δθ je Pose und Gesamtwert (Anhang).
- `reihe10_posen_karte`: Tischlagen und Roboterbasis in der Weltebene (Anhang, Kontext).

## Tabelle `tabellen/reihe10_kennzahlen.csv`

| Spalte | Bedeutung |
|---|---|
| `gruppe` | `pose_1` … `pose_6`, `pose_1_180grad`, `gesamt` (Posen 1–6), `180grad_blattfest`, `180grad_weltfest` |
| `pose`, `lage` | Pose (1–6) und Tischlage (`0grad`, `180grad`); leer bei `gesamt` und 180°-Zerlegung |
| `layer` | 1 (Deckenkamera) oder 2 (Handkamera) |
| `achse` | `x` oder `y` (Blatt-KS) |
| `n` | Anzahl der Versuche (bei `gesamt`: 30 Einzelwerte) |
| `mu_mm` | Richtigkeit μ (Mittel), bei `gesamt` das Mittel der Posenmittel |
| `sigma_mm` | Präzision σ (ddof 1); bei `gesamt` σ_innen |
| `ki95_mm` | Halbe Breite des 95-%-Konfidenzintervalls von μ |
| `signifikant` | `True`, wenn \|μ\| > KI95 |
| `rms_mm` | Genauigkeit, RMS der Einzelfehler (bei `gesamt` über alle 30 Werte) |
| `sigma_zwischen_mm` | Nur bei `gesamt`: Standardabweichung der Posenmittel |

Die 180°-Zerlegungszeilen tragen nur `mu_mm`; die übrigen Spalten bleiben leer.

## CSV-Spalten

`csv/reihe10_versuche.csv` (eine Zeile je Versuch, 70 Zeilen):

| Spalte | Bedeutung |
|---|---|
| `versuch`, `datei` | Versuchsnummer und Dateiname. `datei` steht bei `versuch_041.json` mit intern Nummer 43 (Dateiname maßgeblich). |
| `ordner`, `pose`, `lage` | Ordner, Pose (1–6) und Tischlage (`0grad`, `180grad`) |
| `layer` | 1 (`coarse`, Deckenkamera) oder 2 (`precise`, Handkamera) aus `client.table.precision` |
| `gespeichert` | Speicherzeitpunkt; Sortierschlüssel innerhalb Pose und Lage |
| `ok` | `messung.ok` (alle Zeilen `True`, sonst bricht das Skript ab) |
| `dx_mm`, `dy_mm` | Ablage der Würfelmitte gegen die Zielmitte im Blatt-KS |
| `dtheta_deg` | Drehwinkel, umgebrochen in [−45, 45) (Würfel ist 90°-symmetrisch) |
| `r_mm` | Abstand Würfelmitte zur Zielmitte |
| `zone` | `gruen`, `gelb`, `rot` oder `ausserhalb` (Würfeldiagonale + 1/3/5 mm) |
| `tisch_x_m`, `tisch_y_m`, `tisch_yaw_deg` | Tischursprung in der Welt und Yaw |
| `basis_x_m`, `basis_y_m`, `basis_yaw_deg` | Roboterbasis in der Welt |
| `max_speed` | Maximalgeschwindigkeit der Bewegung (`client.speeds.maxSpeed`) |
| `kalibrierung_id` | Kalibrierung der Handkamera (`pi.calibration`) |

`csv/reihe10_quellen.csv` (eine Zeile je gelesener JSON-Datei):

| Spalte | Bedeutung |
|---|---|
| `datei` | Pfad relativ zu `~/ADP/messdaten` |
| `bytes` | Dateigröße in Byte |
| `sha256` | SHA-256 der Datei |
| `gespeichert` | Speicherzeitpunkt aus der Datei |

## Ergebnisse

Rundung auf 0,1 mm, Zahlen aus `tabellen/reihe10_kennzahlen.csv`.

- **Layer 2, y:** Gesamtmittel −4,3 mm, signifikant. Alle sechs Posen sind negativ (−1,7 bis −6,5 mm). σ_innen 0,8 mm. Das ist ein klarer systematischer Fehler.
- **Layer 2, x:** Gesamtmittel −2,1 mm, nicht signifikant. Der Wert ist posenabhängig: Posen 1–3 liegen bei −4 bis −5,6 mm, Posen 5 und 6 bei etwa +1 mm.
- **Layer 1:** σ_innen 4,4 mm (x) und 5,2 mm (y). Die y-Richtung ist systematisch negativ (−7,6 mm, signifikant).
- **180°, Layer 2:** x von −3,9 auf −0,9 mm, y von −3,3 auf +0,9 mm. Blatt- und weltfester Anteil liegen je bei etwa 1 bis 2,4 mm.
- **180°, Layer 1:** x von +14,1 auf −11,1 mm, Vorzeichenwechsel; weltfester Anteil etwa 12,6 mm. Die Gruppe enthält den Ausreißer Versuch 75 (dx +14,6 mm, dy +27,5 mm). Das Ergebnis ist daher wenig belastbar.

## Annahmen

- Layer: `client.table.precision` (`coarse` = Layer 1, Deckenkamera; `precise` = Layer 2, Handkamera). Die Layer-1-JSONs tragen den Hinweis „nur grob verortet (Layer 1)“.
- Versuch 077 ist gelöscht (kein Würfelmarker). Versuch 082 wurde nie gespeichert. Versuch 075 bleibt drin (gültig, 31 mm).
- Tischrechteck in der Karte: Ursprung ist die Ecke, die Fläche liegt in +x 0,70 m und +y 0,35 m. Bestätigt, da die Tischmitten von P1 und P1 180° ca. 3 cm auseinanderliegen.
- Pose 6 liegt fast deckungsgleich mit der 180°-Lage.
- Kalibrierung Handkamera: `cam_flange@2026-11-10T10:41:51Z-offline` (aus den JSONs).
