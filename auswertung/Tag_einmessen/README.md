# Tag einmessen (Anhang G)

Abbildung `fig:tag-einmessen-aufnahme`: Handkamerabild beim Einmessen eines Tags mit erwarteter und gefundener
Bezugskante. Reduzierte Fassung der Debug-Ansicht aus dem Betrieb (`tagloc.reference_overlay`).

## Ausführen

```
python Tag_einmessen/extrahieren_tag_einmessen.py   # --daten, --adp-src; schreibt csv/*.csv
python Tag_einmessen/plot_tag_einmessen.py          # abbildungen/tag_einmessen_aufnahme.pdf
```

Python mit OpenCV (z. B. `.venv` des Repos). Code: `src/tagloc` dieses Repos (Detektor-Preset `cam_flange` aus
`vision_server/server.py`: cv2.aruco, tag36h11, Subpixel-Ecken `subpix`; Tag 80 mm), Kantensuche
`tagloc.reference_edges.measure_reference_lines` wie in `MeasureTagReference`.

## Rohdaten

`messdaten/Anhang_D_Tag_einmessen/`: vier Rohbilder der Handkamera (D415, 1920 × 1080) vom 14.12.2026, Tag 3 auf
der Aluprofil-Tischplatte, ca. 25 cm Abstand. Verwendet wird `cam_flange_20261214-151343.png`; die anderen drei
zeigen dieselbe Szene aus leicht anderen Posen (151412 um 90° gedreht an der Stirnseite).

## Annahmen

- Für die Aufnahme gibt es kein Messprotokoll und keinen Katalogeintrag. Die Bezugskanten werden direkt im Tag-KS
  vorgegeben (Modul-KS = Tag-KS, Startwert = Einheit), Kantenhöhe = Tag-Ebene.
- Abgelesen liegen die Kanten bei Vorderkante y = −50 mm und Seitenkante x = −46 mm. Der Startwert ist bewusst
  versetzt (Vorderkante 4 mm, Seitenkante 4 mm und 1°), wie ein von Hand gemessener Katalogwert, damit erwartete und
  gefundene Kante in der Abbildung unterscheidbar sind. Die Suche (Suchband ±15 mm) läuft unverändert und findet die
  realen Kanten (Versatz +3,61 mm bzw. −4,20 mm, Restfehler 0,28 bzw. 0,46 px, nicht mehrdeutig;
  `csv/tag_einmessen_kanten.csv`).
- Ausnahme von „Plot liest nur CSV“: Das Foto selbst ist Hintergrund der Abbildung. Das Plotskript liest seinen Pfad aus
  `csv/tag_einmessen_quellen.csv` und prüft den sha256. Alle eingezeichneten Elemente kommen aus
  `csv/tag_einmessen_geometrie.csv`.
- Aufbau: oben das Gesamtbild (symmetrisch um die Tag-Mitte, ±700 × ±520 px), darunter beide Suchstreifen vergrößert.
- Eingezeichnet wie in der Debug-Ansicht im Betrieb, nur ausgedünnt: Tag-Rahmen, Suchbereich (±15 mm um die
  erwartete Kante), erwartete Kante, Kandidatenpunkte (jeder zweite, nur in den Vergrößerungen), verworfene
  RANSAC-Hypothesen (Ausgleichsgerade über ihre Inlier, im Extraktionsskript berechnet) und die gewählte Hypothese.
- Nicht eingezeichnet: Tag-Maske und Messwerte.
