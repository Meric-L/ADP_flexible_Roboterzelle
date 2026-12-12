# Systemcode zum Messstand (nur lesen, nicht ändern)

Kopie aus Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`, Commit `3165885`
(Stand aller Messungen für die Ausarbeitung). Erzeugt am 28.11.2026 mit `git archive`.

| Pfad | Inhalt |
|---|---|
| `src/tagloc/` | Tag-Erkennung, Posen, Kamera- und Modullokalisierung wie im Betrieb |
| `config/tagmap.json` | Tagkarte mit den Welt-Tags 583–586 (200 mm, z = 0) |
| `data/calibration/cam_ceiling.json` | Kalibrierung Deckenkamera `cam_ceiling@2026-10-28T16:54:58`, Fisheye, 4056×3040 |
| `data/calibration/cam_flange.json` | Kalibrierung Handkamera laut Branch (die Auswertung nimmt die Kalibrierung aus den JSONs von `lauf_003`) |

Die Detektoreinstellungen stehen als Werte in den Extraktionsskripten (gespiegelt aus
`src/vision_server/server.py`, `PI_APRILTAG_PRESETS`, desselben Commits): Deckenkamera ohne
Subpixel-Ecken, `perspectiveRemovePixelPerCell = 8`; Handkamera mit `subpix`.

Neu erzeugen (im Ordner `Rauschen/`):

    git -C <ADP_flexible_Roboterzelle> archive 3165885 src/tagloc config/tagmap.json \
        data/calibration/cam_ceiling.json data/calibration/cam_flange.json | tar -x -C systemcode_3165885
