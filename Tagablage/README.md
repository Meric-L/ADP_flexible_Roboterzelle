# Ablage direkt auf dem Tag

Einige Use-Case-Versuche legen den Würfel nicht auf die Zielscheibe, sondern direkt auf Tag 3 (`place.source = "tag"`).
Dann fallen Katalog (Lage des Tags am Modul, CAD) und Zielscheibe aus der Kette heraus, es bleiben Lokalisierung und Ausführung.
Verglichen wird mit den Ablagen auf der Zielscheibe derselben Sitzungen (Layer 2, gleiche Kalibrierung).

- Rohdaten: `messdaten/02_use_case_reihen/rwg_branch/reihe_005` (11.11.2026), `main_use-case/reihe_001` (11.11.2026),
  `main_use-case/reihe_010/zusatz_v061-064_nicht_verwendet` (13.11.2026). Kalibrierung Handkamera `cam_flange@2026-11-10T10:41:51Z-offline`.
- `extrahieren_tagablage.py` -> `csv/tagablage.csv`, `csv/tagablage_quellen.csv` (kein Plot, Werte im Text von Kap. 6).
- Systemcode und Kalibrierung: `Rauschen/systemcode_3165885` (Detektor `tagloc`, tag36h11).

Annahmen und Methode:
- Die Pi-Auswertung findet bei Ablage auf dem Tag keine Blattmarker. Die Abweichung wird aus dem Kontrollfoto bestimmt:
  Pose von Tag 3 per solvePnP (IPPE, Kantenlänge aus `pi.apriltag.tag_size_m` = 80 mm), Würfelmarker (ArUco DICT_4X4_50, Id 10)
  im Bild, Sehstrahl zur Markermitte geschnitten mit der Würfeloberseite (`client.cubeSizeM` = 20 mm über der Tagebene).
- Ergebnis im Tag-KS (x rechts, y unten im Tagbild), nicht im Blatt-KS. Für den Vergleich wird nur der Betrag r genutzt.
- Ziel der Ablage ist die Tagmitte. `place.shift` ist nur der Unterschied der Tischmitte zwischen Layer 1 und Layer 2 (Frontend
  `usePickPlaceRun.ts`, `centreShift`), kein Versatz des Ziels.
- Zielscheibe: r, dx, dy direkt aus `messung` der Pi-Auswertung.
- Ausgefallen: `main_use-case/reihe_001/versuch_033` (Foto zeigt nicht den Tisch), `versuch_040` (kein Würfel auf dem Tag,
  Ablage misslungen). Beide nicht bewertbar.
- Die Verdrehung (`dtheta_deg`) ist nur grob, der Aufkleber des Würfelmarkers ist nicht ausgerichtet geprüft.

Ergebnis (10.12.2026): auf dem Tag r = 2,2 bis 4,7 mm (n = 5, Median 2,5 mm), auf der Zielscheibe derselben Sitzungen
r = 1,7 bis 9,5 mm (n = 17, Median 4,6 mm).
