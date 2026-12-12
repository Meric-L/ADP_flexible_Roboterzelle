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
- Detektor, Pose und Kalibrierung stammen aus dem Paket `tagloc` des Messstands (`--adp-src`, Standard: Ordner `Rauschen/systemcode_3165885/src` im Repo, siehe dessen `README.md`; `git archive` von Branch `handauge-schachbrett-offline`, Commit `3165885`, Repo `ADP_flexible_Roboterzelle`):
  `build_detector`, `estimate_tag_pose` (Ecken entzerren, IPPE_SQUARE, LM-Verfeinerung), `load_calibration`.
  - Decke: Voreinstellung `cam_ceiling` aus `vision_server/server.py` des Messstands (Branch `handauge-schachbrett-offline`, Commit `3165885`):
    `tag36h11`, aruco, **keine** Subpixel-Ecken, `perspectiveRemovePixelPerCell = 8`.
    Kalibrierung `data/calibration/cam_ceiling.json` desselben Standes (`cam_ceiling@2026-10-28T16:54:58`, Fisheye).
  - Hand: Voreinstellung `cam_flange`: `tag36h11`, aruco, Subpixel-Ecken (`subpix`), keine weiteren Detektorparameter
    (stimmt mit `pi.apriltag` im JSON ueberein). Kalibrierung: die vom Pi benutzte aus `pi.calibration.content`
    (`cam_flange@2026-11-10T10:41:51Z-offline`, Pinhole, in allen 30 Bildern gleich).

## Ausfuehren

```
python Rauschen/extrahieren_rauschen.py      # --daten, --kalibrierung-decke, --adp-src, --out
python Rauschen/plot_rauschen.py             # schreibt Rauschen/abbildungen/*.pdf
python Rauschen/extrahieren_positionsrauschen.py   # --daten, --adp-src, --tagmap, --kalibrierung-decke, --out
python Rauschen/plot_positionsrauschen.py          # schreibt kamerapose_layer1, modulposition_layer1, tagpose_layer2 (+ Konsolentabelle; nur ecken == pixel)
python Rauschen/tabelle_positionsrauschen.py       # schreibt tabellen/systematik_layer1.tex, subpix_vergleich_layer1.tex (+ Ausgabe auf der Konsole)
```

Hinweis: Layer 1 mittelt im Betrieb 3 Bilder je Job (`samples_per_job = 3`); alle Kennzahlen hier gelten je Einzelbild.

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

- `kamerapose_layer1` (Positionsrauschen-Auswertung): Kamerapose der Decke je Bild, gemeinsame Loesung (`localize_camera`, Joint-PnP ueber alle Ecken der vier Welt-Tags, wie im Job) gegen die Loesung je einzelnem Welt-Tag
  (`T_world_cam = T_world_tag * T_cam_tag^-1`). (a) Abweichungen der Kameraposition vom Mittel, Draufsicht; (b) σ Position (x/y gemittelt, z) und (c) σ Drehung (Kippen = um die Weltachsen x/y, Gieren = um z), logarithmisch, weil die Einzel-Tag-Werte 1-2 Groessenordnungen groesser sind.
- `modulposition_layer1`: Modul-Tags 1 und 3, je Bild, Draufsicht der Abweichungen vom Mittel mit 2σ-Ellipse, 2x2: links `voll3d` (Welt-Kamerapose ∘ Tagpose, wie `tagloc.localize.locate_modules`),
  rechts `strahl_hoehe` (wie das Frontend: `pointOnRayAtHeight` in `cellModules.ts`, Strahl Kameraposition → Tagposition auf die Ebene z = h, Mindeststeigung 0,2, sonst Rueckfall auf die Tagposition).
  Achsen je Tag gleich. Keine Texte unter den Panels (σ und Gieren siehe Konsole bzw. Tabelle `subpix_vergleich_layer1`; h im LaTeX-Caption).
  h = Katalogwert wie im Frontend (`floorZ - bounds.min.z + tag.position.z`), Modulkatalog Revision 38: Tag 1 989 mm, Tag 3 781 mm. Das Mittel von z aus `voll3d` liegt 39 mm (Tag 1) bzw. 43 mm (Tag 3) darunter; das verschiebt nur den Mittelwert.
- `tagpose_layer2`: Layer 2, je Serie ein Panel (5 Panels, 3 + 2), Abweichungen der Tagmitte im Kamerarahmen quer zur Blickrichtung (Δu, Δv; u = Bild-x senkrecht zum Strahl), 2σ-Ellipse; Titel mit Tag, Größe und Abstand, keine Texte unter den Panels. Alle Panels einheitlich in µm.
  Konsole P3 zusaetzlich (30.11.2026): `achsverh` = Achsverhaeltnis der Querellipse, `r_kipp` = |r| zwischen Abweichung entlang ihrer Hauptachse und Kippung der Tag-Normale in der Querebene (groessere der beiden Achsen); zeigt die Kopplung Querlage/Neigung als Ursache der Ellipse.
  Zuordnung: `lauf_003` Tag 2, `lauf_005` Tag 583, `lauf_006` Tag 584, `lauf_007` Tag 585, `lauf_008` Tag 586 (jeweils 30/30 Detektionen). `lauf_004` (Tag 583) ist auf Entscheidung des Nutzers ausgeschlossen (nicht in Extraktion, CSV und Quellen-CSV).
- Tabellen (`tabellen/*.tex`, booktabs, Dezimalkomma als Text): `systematik_layer1` (Reprojektionsfehler gemeinsam gegen je Welt-Tag; mittleres z der Module `voll3d` gegen Katalog-h) und `subpix_vergleich_layer1` (σ je Einzelbild, Ecken `pixel` gegen `subpix`, Faktor = σ_pixel / σ_subpix; Faktor < 1 heißt: subpix streut mehr).
- `positionsrauschen_layer1` wurde mit dem Detektor des Messstands (ohne Subpixel-Ecken) neu erzeugt; `positionsrauschen_layer2` bleibt unveraendert (CSV identisch).

## CSV-Spalten

`csv/kamerapose_layer1.csv` (je Bild, Eckenvariante und Verfahren): `serie, ecken` (`pixel` = Betrieb, `subpix` = Vergleich mit Subpixel-Ecken; Plots nutzen nur `pixel`), `bild, verfahren` (`gemeinsam`, `einzeln_583`-`einzeln_586`), `tag_id` (nur Einzel), `loeser` (`joint`, `single`), `n_welttags`, `reproj_px`
(Joint: RMS ueber alle Ecken), `x_mm, y_mm, z_mm` (Kameraposition im Welt-KS), `q_w..q_z` (Rotation Welt-Kamera als Quaternion).

`csv/modulposition_layer1.csv` (je Bild, Eckenvariante, Tag, Verfahren): `serie, ecken, bild, tag_id, verfahren` (`voll3d`, `strahl_hoehe`), `x_mm, y_mm, z_mm` (Welt-KS), `yaw_deg` (Gieren des Tags in der Welt),
`reproj_px` (Einzel-Tag-PnP), `n_welttags`, `hoehe_h_mm` (Ebene fuer `strahl_hoehe`).

`csv/tagpose_layer2.csv` (je Bild und Tag): `serie, bild, tag_id, groesse_mm, reproj_px, px_pro_mm`, `x_mm, y_mm, z_mm` (Tagmitte im Kamerarahmen), `q_w..q_z` (Rotation Kamera-Tag).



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
- `lauf_005`-`lauf_008` haben kein JSON; angenommen wird dieselbe Kalibrierung wie in `lauf_003` (gleicher Tag 27.11., Kalibrierung vom 10.11. in Kraft). Die Welt-Tag-Serien werden mit Detektor `cam_flange` (subpix) und Tag-Groesse 200 mm aus der Tagkarte ausgewertet, ohne Reprojektionsgrenze.
- Hoehe h des Verfahrens `strahl_hoehe`: aus dem Modulkatalog (Revision 38, 27.11.2026, nach der Messung vom 26.11.): Tag 1 989 mm, Tag 3 781 mm. Laut Nutzer standen Tag 1 (ROBOT_FRANKA) und Tag 3 (MOD-8) am 26.11.2026 an den Katalogpositionen.
- Die Welt-Tag-Karte (583-586) wurde mit einem Lasermessgeraet gemessen, Unsicherheit ±2 mm; das ist nur ein Plausibilitaetsrahmen, die Streuung (σ) ist davon unabhaengig.
- `lauf_004` ist auf Entscheidung des Nutzers ausgeschlossen.
- `lauf_007` (Tag 585) zeigt in einzelnen Bildern Normalen-Spruenge von 1,3 bis 2,5°, vermutlich die IPPE-Mehrdeutigkeit (zwei Loesungen der planaren Pose); die Ausreisser bleiben wie ausgewertet im Plot und in den σ.
- Subpixel-Vergleich Layer 1 (`ecken = subpix`): gleiche 25 Bilder, gleicher Detektor `cam_ceiling` plus `subpixel_corner_refinement=True, corner_refinement_method="subpix"`, `perspectiveRemovePixelPerCell = 8`; nur fuer den Ausblick, die Abbildungen zeigen den Betriebszustand (`pixel`).
- Layer 1: ein Einzel-Tag-PnP je Tag in 1,6 bis 2,7 m Abstand; Layer 2: Einzel-Tag-PnP in ca. 0,35 m Abstand (3,9 px/mm).
- Ecken und Pose kommen unveraendert aus `tagloc` (gleiche Eckenreihenfolge, Entzerrung und Loesung wie im System); eigene Eckenordnung oder pupil_apriltags gibt es nicht mehr.
- Gesaettigte Pixel (0 oder 255 in irgendeinem Bild der Gruppe) sind ausgeschlossen.

## Quellen-CSV und Systemcode

- `csv/rauschen_quellen.csv` und `csv/positionsrauschen_quellen.csv`: jede eingelesene Rohdatei (relativ zu `messdaten/`) mit Bytes und sha256. Sie werden von den Extraktionsskripten mitgeschrieben.
- `systemcode_3165885/`: unveränderte Kopie von `tagloc`, Tagkarte und Kalibrierungen des Messstands (Herkunft in `systemcode_3165885/README.md`). Nicht bearbeiten; bei einem neuen Messstand einen neuen Ordner mit dem neuen Commit anlegen.
