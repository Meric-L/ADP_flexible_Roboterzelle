# Rauschen

Bildrauschen beider Kameras und das daraus folgende Positionsrauschen.
Regel: `extrahieren_rauschen.py` macht aus Rohdaten (PNG/JSON) CSVs, `plot_rauschen.py` liest nur die CSVs.

## Datenquellen

- Layer 1 (Decke, `cam_ceiling`): `<daten>/03_messkette/LV1_Messrauschen/lauf_001/*.png`, 25 Bilder 4056x3040, statische Szene.
- Layer 2 (Hand, `cam_flange`): `<daten>/01_roboter_wiederholgenauigkeit/rohdaten/2026-11-26_120133_kinematik/02_rauschen/r_*.png|json`,
  50 Bilder 1920x1080, 5 Gelenkposen mit je 10 Bildern (Gruppen `pose_1`..`pose_5`, nach `client.target.joints`).
- Deckenkalibrierung: `ADP_flexible_Roboterzelle/data/calibration/cam_ceiling.json` (Fisheye).

## Ausfuehren

```
python Rauschen/extrahieren_rauschen.py      # --daten, --kalibrierung-decke, --out
python Rauschen/plot_rauschen.py             # schreibt Rauschen/abbildungen/*.pdf
```

## Abbildungen (nur PDF, `abbildungen/`)

- `bildrauschen`: Median (und 95-%-Quantil) der Pixel-Std je Grauwertklasse, beide Layer.
- `positionsrauschen_vergleich`: (a) Eckenlage in Pixel, (b) Position in mm, beide Layer.
- `positionsrauschen_layer1`: Abweichungen der Tagmitte vom Mittel (x-y, Kamerarahmen), ein Panel je Tag, mit 2σ-Ellipse.
- `positionsrauschen_layer2`: Abweichungen der Brettmitte (Pi) vom Mittel je Pose in µm, mit 2σ-Ellipse.

## CSV-Spalten

`csv/rauschen_pixel.csv` (zeitliches Pixelrauschen je Gruppe und Grauwertklasse):
`layer, kamera, serie, gruppe, n_bilder, grau_von, grau_bis` (Klasse des mittleren Grauwerts; 0-256 = alle),
`n_pixel` (ungesaettigte Pixel), `sigma_rms` (Wurzel aus mittlerer Varianz), `sigma_median`, `sigma_p95` (Std je Pixel, ddof=1),
`n_gesaettigt` (Pixel mit Wert 0 oder 255 in mindestens einem Bild, je Gruppe gleich).

`csv/rauschen_position.csv` (je Bild und Merkmal):
`layer, kamera, serie, gruppe, bild, merkmal, art` (`ecke`, `tagmitte`, `brettmitte`), `groesse_mm` (Tagkante),
`u_px, v_px` (Bildlage), `x_mm, y_mm, z_mm` (Lage im Kamerarahmen bzw. Brettmitte des Pi), `px_pro_mm`, `rot_deg`,
`quelle` (`eigen` = hier berechnet, `pi` = Messung des Pi aus dem JSON).

## Annahmen

- Das Bildrauschen-Diagramm zeigt den Median der Pixel-Std je Grauwertklasse (gestrichelt: 95-%-Quantil), nicht den RMS:
  der RMS wird von wenigen Kantenpixeln dominiert (z. B. Layer 1, Klasse 160-176: RMS 7,1, Median 1,7), die Helligkeit je Bild ist stabil.
  Layer 2 wird als n_pixel-gewichteter Mittelwert der Posen-Mediane gepoolt.
- Layer 2 im Positionsdiagramm ist die Brettmitte des Pi (Mittel ueber ca. 40 Ecken, 4,4 px/mm), Layer 1 ein Einzel-Tag-PnP in 1,6 bis 2,6 m Abstand.

- ChArUco-Brett real gemessen: Feld 24,982 mm, Marker 18,487 mm (JSON nennt 25 / 18,5 mm); fuer das Pixelrauschen ohne Einfluss.
- Decke: AprilTag-Ecken werden mit dem Fisheye-Modell entzerrt, dann `solvePnP` (IPPE_SQUARE). Nur Tags 1, 3, 583, 585, 586
  (583-586: 200 mm, sonst 80 mm); je Bild zaehlt die sicherste Detektion je Tag.
- Eckenreihenfolge: pupil_apriltags (links unten, rechts unten, rechts oben, links oben) passt zu Objektpunkten
  (-s/2,-s/2 ...) in der Reihenfolge (-s/2,s/2),(s/2,s/2),(s/2,-s/2),(-s/2,-s/2) (Variante "B" im Skript, Reprojektionsfehler < 0,25 px).
- Gesaettigte Pixel (0 oder 255 in irgendeinem Bild der Gruppe) sind ausgeschlossen.
- Bilder mit `messung.ok = false` werden uebersprungen.
- pupil_apriltags stuerzt beim Zerstoeren des Detektors ab; das Skript beendet sich deshalb mit `os._exit(0)`.
