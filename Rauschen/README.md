# Rauschen

Bildrauschen beider Kameras und das daraus folgende Positionsrauschen.
Regel: `extrahieren_rauschen.py` macht aus Rohdaten (PNG/JSON) CSVs, `plot_rauschen.py` liest nur die CSVs.

## Datenquellen

- Layer 1 (Decke, `cam_ceiling`): `<daten>/03_messkette/LV1_Messrauschen/lauf_001/*.png`, 25 Bilder 4056x3040, statische Szene.
  Ausgewertet werden die Tags 1, 3 (80 mm) und 583-586 (200 mm), alle in 25/25 Bildern; andere Ids (z. B. ein einzelnes Tag 2) werden ignoriert.
- Layer 2 (Hand, `cam_flange`): `<daten>/03_messkette/LV2_Messrauschen/lauf_003/r_001..r_030.png|json`,
  30 Standbilder 1920x1080, Roboter in einer Stellung, 27.11.2026 09:24:08-09:24:58 (Gruppe `statisch`).
  Sichtbar ist ein AprilTag (Id 2, 80 mm, `pi.apriltag.tag_size_m`), 30/30 Detektionen. Die Pi-eigene `messung` (Brett erwartet, schlaegt fehl) wird nicht benutzt.
  Herkunft: Repo `ADP_flexible_Roboterzelle`, Branch `roboter-wiederholgenauigkeit`, Commit `e9e3736`.
- Detektor, Pose und Kalibrierung stammen aus dem Paket `tagloc` des laufenden Systems (`--adp-src`, Standard `ADP_flexible_Roboterzelle/src`):
  `build_detector`, `estimate_tag_pose` (Ecken entzerren, IPPE_SQUARE, LM-Verfeinerung), `load_calibration`.
  - Decke: Voreinstellung `cam_ceiling` aus `vision_server/server.py`: `tag36h11`, aruco, Subpixel-Ecken (`subpix`),
    `perspectiveRemovePixelPerCell = 8`. Kalibrierung `ADP_flexible_Roboterzelle/data/calibration/cam_ceiling.json` (Fisheye).
  - Hand: Voreinstellung `cam_flange`: `tag36h11`, aruco, Subpixel-Ecken (`subpix`), keine weiteren Detektorparameter
    (stimmt mit `pi.apriltag` im JSON ueberein). Kalibrierung: die vom Pi benutzte aus `pi.calibration.content`
    (`cam_flange@2026-11-10T10:41:51Z-offline`, Pinhole, in allen 30 Bildern gleich).

## Ausfuehren

```
python Rauschen/extrahieren_rauschen.py      # --daten, --kalibrierung-decke, --adp-src, --out
python Rauschen/plot_rauschen.py             # schreibt Rauschen/abbildungen/*.pdf
```

## Abbildungen (nur PDF, `abbildungen/`)

- `bildrauschen`: Median (und 95-%-Quantil) der Pixel-Std je Grauwertklasse, beide Layer.
- `positionsrauschen_vergleich`: (a) Eckenlage in Pixel, (b) Lage der Tagmitte in mm (Layer 1: sechs Tags, Layer 2: der eine Tag der stationaeren Serie).
- `positionsrauschen_layer1`: Positionsrauschen der Tagmitte je Tag (1, 3, 583-586), zerlegt in quer und entlang der Blickrichtung
  (Strahl Kameraursprung-Tagmittel). σ_entlang = Std der Komponente entlang des Strahls, σ_quer = je Querachse
  (sqrt(Σ|q|²/(2(n-1)))), also mit einem 1D-σ vergleichbar. Darstellung: Raster 4 Spalten x 2 Zeilen in Textbreite (Schrift in Endgroesse: Titel/Achsen 11 pt, Rest 10 pt; Zeile ModulTags: Tag 1, 3 und Legende, Zeile WorldTags: 583-586), ein Panel je Tag (Δx, Δy im Kamerarahmen, 25 Abweichungen vom Mittel, gestrichelte 2σ-Ellipse, eigene symmetrische Achsen) mit der projizierten Blickrichtung (graue Linie durch 0) und darunter σ quer/entlang. Grund: ein Einzel-Tag liefert seinen Abstand
  deutlich ungenauer als die Querlage, der Abstandsfehler verschiebt den Punkt auf dem Kamerastrahl (radial gestreckte x-y-Wolken).
  Die Konsolenausgabe enthaelt zusaetzlich Strahlwinkel zur optischen Achse und den Winkel zwischen Hauptachse der x-y-Kovarianz und der radialen Richtung.
- `positionsrauschen_layer2`: dasselbe fuer die stationaere Handkamera-Serie (Tag 2): ein Panel in Groesse eines Layer-1-Panels (30 Abweichungen vom Mittel, 2σ-Ellipse, projizierte Blickrichtung), σ quer/entlang darunter, Legende rechts, Textbreite.
  Einheit automatisch (µm, wenn alle σ < 0,1 mm). Der Strahl liegt nur ca. 5 Grad neben der optischen Achse, die projizierte Blickrichtung ist daher kurz und nur grob bestimmt.

## CSV-Spalten

`csv/rauschen_pixel.csv` (zeitliches Pixelrauschen je Gruppe und Grauwertklasse):
`layer, kamera, serie, gruppe, n_bilder, grau_von, grau_bis` (Klasse des mittleren Grauwerts; 0-256 = alle),
`n_pixel` (ungesaettigte Pixel), `sigma_rms` (Wurzel aus mittlerer Varianz), `sigma_median`, `sigma_p95` (Std je Pixel, ddof=1),
`n_gesaettigt` (Pixel mit Wert 0 oder 255 in mindestens einem Bild, je Gruppe gleich).

`csv/rauschen_position.csv` (je Bild und Tag: vier Eckzeilen und eine Mittezeile):
`layer, kamera, serie, gruppe, bild, tag_id, merkmal, art` (`ecke`, `tagmitte`), `groesse_mm` (Tagkante),
`u_px, v_px` (Bildlage), `x_mm, y_mm, z_mm` (Tagmitte im Kamerarahmen, tvec*1000), `reproj_px` (Reprojektionsfehler, RMS der vier Ecken),
`px_pro_mm` (mittlere Kantenlaenge in px / Tagkante), `quelle` (`tagloc`).

## Annahmen

- Das Bildrauschen-Diagramm zeigt den Median der Pixel-Std je Grauwertklasse (gestrichelt: 95-%-Quantil), nicht den RMS:
  der RMS wird von wenigen Kantenpixeln dominiert (z. B. Layer 1, Klasse 160-176: RMS 7,1, Median 1,7), die Helligkeit je Bild ist stabil.
  Layer 2 wird als n_pixel-gewichteter Mittelwert der Posen-Mediane gepoolt.
- Layer 1: ein Einzel-Tag-PnP je Tag in 1,6 bis 2,7 m Abstand; Layer 2: Einzel-Tag-PnP in ca. 0,35 m Abstand (3,9 px/mm).
- Ecken und Pose kommen unveraendert aus `tagloc` (gleiche Eckenreihenfolge, Entzerrung und Loesung wie im System); eigene Eckenordnung oder pupil_apriltags gibt es nicht mehr.
- Gesaettigte Pixel (0 oder 255 in irgendeinem Bild der Gruppe) sind ausgeschlossen.
