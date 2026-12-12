# Systemcode zum Messstand (nur lesen, nicht ändern)

Kopie aus Repo `ADP_flexible_Roboterzelle`, Branch `handauge-schachbrett-offline`, Commit `3165885`
(Stand aller Messungen für die Ausarbeitung). Erzeugt am 28.11.2026 mit `git archive`.

| Pfad | Inhalt |
|---|---|
| `src/tagloc/` | Brett-/Tag-Erkennung, Posen, Linsenmodell (`boards.py`, `calibration.py`, `handeye*.py`, `pose.py`, `lens.py`, `geometry.py`), identisch zu `Rauschen/systemcode_3165885/src/tagloc` |
| `src/use_case_eval/` | Zielblatt-Geometrie (`target.py`: Blattmarker 0–3, 20 mm, Mittelpunkte ±45 mm) und Blattpose-Messung (`measure.py`, `solvePnP` IPPE auf entzerrten Ecken) |
| `config/`, `data/calibration/` | wie in `Rauschen/systemcode_3165885` (hier nicht benutzt) |

Neu erzeugen (im Ordner `Kalibrierung/`):

    git -C <ADP_flexible_Roboterzelle> archive 3165885 src/tagloc src/use_case_eval config/tagmap.json \
        data/calibration/cam_ceiling.json data/calibration/cam_flange.json | tar -x -C systemcode_3165885

(`src/tagloc`, `config`, `data` wurden aus der Kopie unter `Rauschen/` übernommen, `src/use_case_eval` direkt aus dem Commit gezogen.)
