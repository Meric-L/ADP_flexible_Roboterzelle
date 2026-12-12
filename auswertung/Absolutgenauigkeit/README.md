# Absolutgenauigkeit der Modullage

Messreihe vom 07.12.2026: Tisch in fünf Lagen, Position von Tag 3 mit dem Laser-Entfernungsmesser (Bosch GLM 40-31)
gegen eine Messung mit Layer 1 und eine mit Layer 2. Keine Ablage, keine Wiederholungen; die Wiederholgenauigkeit
kommt aus dem Anwendungsfall (Reihe11/).

- Rohdaten: `messdaten/Absolutgenauigkeit_Tag3.csv` (von Sven aus Lasermessung und `tag-positionen_*.json` erstellt).
- `extrahieren_absolutgenauigkeit.py` -> `csv/absolutgenauigkeit.csv`, `csv/absolutgenauigkeit_quellen.csv`
- `tabelle_absolutgenauigkeit.py` -> `tabellen/absolutgenauigkeit.tex` (= LaTeX `Tabellen/Kapt6/absolutgenauigkeit.tex`)

Annahmen:
- Sollposition und Abweichungen werden aus Svens CSV übernommen, nicht neu gerechnet.
- Lage 1: Eckpunkt P1 nur aus zwei Abständen bestimmt (Hinweis in der CSV), in der Tabelle mit Stern markiert.
- Die Diagonale P1-P2 ist in allen Lagen derselbe Tisch; ihre Spannweite (9,4 mm) zeigt die Konsistenz der Referenz.

Python: `~/ADP/ADP_flexible_Roboterzelle/.venv/bin/python` (matplotlib nicht nötig).
