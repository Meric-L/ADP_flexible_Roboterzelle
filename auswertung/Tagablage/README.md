# Ablage direkt auf dem Tag

Einige Use-Case-Versuche legen den Würfel nicht auf die Zielscheibe, sondern direkt auf Tag 3 (`place.source = "tag"`).
Dann fallen Katalog (Lage des Tags am Modul, CAD) und Zielscheibe aus der Kette heraus, es bleiben Lokalisierung und Ausführung.
Verglichen wird mit den Ablagen auf der Zielscheibe derselben Sitzungen (Layer 2, gleiche Kalibrierung).

- Rohdaten: `messdaten/02_use_case_reihen/rwg_branch/reihe_005` (11.11.2026), `main_use-case/reihe_001` (11.11.2026),
  `main_use-case/reihe_010/zusatz_v061-064_nicht_verwendet` (13.11.2026), `main_use-case/reihe_012` (07.12.2026, nur Tag,
  aus `origin/handauge-schachbrett-offline` Commit `7e7f04a`). Kalibrierung Handkamera `cam_flange@2026-11-10T10:41:51Z-offline`.
- `extrahieren_tagablage.py` -> `csv/tagablage.csv`, `csv/tagablage_kennwerte.csv`, `csv/tagablage_quellen.csv`
  (kein Plot, Werte im Text von Kap. 6).
- Systemcode und Kalibrierung: `Rauschen/systemcode_3165885` (Detektor `tagloc`, tag36h11).

Annahmen und Methode (seit 12.12.2026):
- Die Ablage auf dem Tag wird mit der Messung des Systems bestimmt, genau wie auf der Pi
  (`vision_server/runner/save_use_case_image.py`): Kalibrierung aus `pi.calibration.content` (`tagloc.calibration.load_calibration`),
  Referenz aus `client.reference` (`_reference_from_metadata`, kind "tag", Tag 3, 80 mm), Aufkleber-Versatz des Reihenordners
  (`use_case_eval.live.load_sticker_offset`), Messung `use_case_eval.measure.measure_trial` (Aussenrand des Tags, Kanten subpixelgenau).
  Code aus `src/` dieses Repos.
- Zielscheibe: r, dx, dy direkt aus `messung` der Pi-Auswertung.
- Fuer Reihe 12 stehen die damaligen Pi-Werte als `pi_*` daneben; die Messung hier weicht davon in r um hoechstens 0,007 mm ab.
- Ausgefallen: `main_use-case/reihe_001/versuch_033` und `versuch_040` (kein Wuerfelmarker erkannt). Nicht bewertbar.
- Vorher (bis 11.12.2026) wurden die vier Tag-Versuche aus `rwg_branch/reihe_005` mit einer eigenen Fotomessung ausgewertet
  (solvePnP IPPE ohne LM-Verfeinerung, pixelgenaue Ecken). Sie ergab dort r = 2,2 bis 4,7 mm; die Systemmessung ergibt
  0,4 bis 4,8 mm.

Ergebnis (12.12.2026, `csv/tagablage_kennwerte.csv`): auf dem Tag r = 0,36 bis 5,40 mm (n = 9, Median 4,75 mm, alle mit der
Systemmessung), auf der Zielscheibe der Sitzungen vom 11. und 13.11. r = 1,66 bis 9,50 mm (n = 17, Median 4,56 mm). Reihe 12 hat
keine Zielscheiben-Versuche in derselben Sitzung.
