# Abbildungen und Tabellen der Thesis ↔ Skripte

Welche Abbildung bzw. Tabelle der Ausarbeitung (Branch `latex-ausarbeitung`) von welchem Skript in `auswertung/`
erzeugt wird. Nummern nach dem Build vom 12.12.2026; sie können sich verschieben, eindeutig ist das LaTeX-Label.

Ablauf je Zeile: `extrahieren_*.py` (Rohdaten aus `ADP_MESSDATEN` → CSV) → Plot- bzw. Tabellenskript (nur CSV →
PDF/TEX) → Kopie in `latex/Bilder/Kapt6/` bzw. `latex/Tabellen/Kapt6/`. Alle Skripte dieser Liste wurden mit
KI (Claude Opus 5.5, Anthropic, über Claude Code) erstellt. Eigenleistung: Messdaten beschrieben und vorgegeben,
wie sie ausgewertet werden sollen; Ergebnisse abgewogen und geprüft (siehe KI-Hilfsmittel-Verzeichnis der Thesis).

## Abbildungen

| Nr. | Label | Inhalt | Datei in der Thesis | Erzeugt von (Ordner `auswertung/…`) | CSV |
|---|---|---|---|---|---|
| 5.1 | `fig:kamerapose_decke` | Streuung der Kamerapose der Deckenkamera | `kamerapose_layer1.pdf` | `Rauschen/extrahieren_positionsrauschen.py` → `Rauschen/plot_positionsrauschen.py` | `Rauschen/csv/kamerapose_layer1.csv` |
| 5.2 | `fig:modulposition_decke` | Positionsrauschen der ModulTags, Deckenkamera | `modulposition_layer1.pdf` | wie 5.1 | `Rauschen/csv/modulposition_layer1.csv` |
| 5.3 | `fig:tagpose_hand` | Streuung der Tagmitte, Handkamera | `tagpose_layer2.pdf` | wie 5.1 | `Rauschen/csv/tagpose_layer2.csv` |
| 5.4 | `fig:wiederholgenauigkeit` | Wiederholgenauigkeit und Rückkehr des Roboters | `wiederholgenauigkeit.pdf` | `Roboter/extrahieren_roboter.py` → `Roboter/plot_roboter.py` (`roboter_kern.py`) | `Roboter/csv/roboter_bilder.csv`, `roboter_rueckkehr.csv` |
| 5.5 | `fig:raumskizze` | Tischlagen des Anwendungsfalls (Draufsicht) | `raumskizze.pdf` (= `Reihe11/abbildungen/raumskizze_ohne_richtungen.pdf`) | `Reihe11/extrahieren_reihe11.py` → `Reihe11/plot_ablage.py` | `Reihe11/csv/reihe11_raum.csv` |
| 5.6 | `fig:ablage` | Ablagefehler je Pose, Layer 1 gegen 2 | `ablage.pdf` | `Reihe11/extrahieren_reihe11.py` → `Reihe11/plot_ablage.py` | `Reihe11/csv/reihe11_ablage.csv` |
| 5.7 | `fig:zerlegung` | Zerlegung in Lokalisierung und Ausführung | `zerlegung.pdf` | `Reihe11/extrahieren_zerlegung.py` → `Reihe11/plot_zerlegung.py` | `Reihe11/csv/reihe11_zerlegung.csv` |
| 5.17 | `fig:distanzstuecke` | Distanzstück- und Seitentest (Intrinsik Handkamera) | `distanzstuecke.pdf` | `Kalibrierung/extrahieren_kalibrierung.py` → `Kalibrierung/plot_kalibrierung.py` | `Kalibrierung/csv/distanzstuecke.csv` |
| 5.18 | `fig:drehtest` | Drehtest der Hand-Auge-Kalibrierung | `drehtest.pdf` | wie 5.17 | `Kalibrierung/csv/drehtest_versuche.csv` |
| B.1 | `fig:modullage` | Gemessene Modullage je Tischlage | `modullage.pdf` | `Reihe11/extrahieren_reihe11.py` → `Reihe11/plot_reihe11.py` | `Reihe11/csv/reihe11_lage.csv` |
| B.2 | `fig:drehung` | Verdrehung des abgelegten Würfels | `drehung.pdf` | `Reihe11/plot_ablage.py` | `Reihe11/csv/reihe11_ablage.csv` |
| D.1 | `fig:tag-einmessen-aufnahme` | Handkamerabild beim Einmessen eines Tags (erwartete und gefundene Bezugskante) | `Bilder/Anhang/tag_einmessen_aufnahme.pdf` | `Tag_einmessen/extrahieren_tag_einmessen.py` → `Tag_einmessen/plot_tag_einmessen.py` | `Tag_einmessen/csv/tag_einmessen_geometrie.csv` |

## Tabellen

| Nr. | Label | Inhalt | Datei in der Thesis | Erzeugt von | CSV |
|---|---|---|---|---|---|
| 5.5 | `tab:systematik_decke` | Systematische Befunde der Deckenkamera | `systematik_layer1.tex` | `Rauschen/tabelle_positionsrauschen.py` | `Rauschen/csv/kamerapose_layer1.csv`, `modulposition_layer1.csv` |
| 5.6 | `tab:roboter_kennwerte` | Kennwerte des Roboters (RP) | `roboter_kennwerte.tex` | `Roboter/tabelle_roboter.py` | `Roboter/csv/roboter_bilder.csv`, `roboter_rueckkehr.csv` |
| 5.8 | `tab:absolutgenauigkeit` | Absolute Lage von Tag 3 gegen Lasermessung | `absolutgenauigkeit.tex` | `Absolutgenauigkeit/extrahieren_absolutgenauigkeit.py` → `tabelle_absolutgenauigkeit.py` | `Absolutgenauigkeit/csv/absolutgenauigkeit.csv` |
| 5.9 | `tab:ablage` | Ablagefehler je Pose (μ, AP, RP nach ISO 9283, Treffer) | `ablage.tex` | `Reihe11/plot_ablage.py` (AP/RP: `Reihe11/auswerten_iso9283.py`) | `Reihe11/csv/reihe11_ablage.csv`, `reihe11_iso9283.csv` |
| 5.13 | `tab:kalibrierung_kennwerte` | Kennwerte der Kalibrierungen | `kalibrierung_kennwerte.tex` | `Kalibrierung/tabelle_kalibrierung.py` | `Kalibrierung/csv/kalibrierung_ergebnis.csv`, `distanzstuecke.csv`, `drehtest_versuche.csv` |
| 6.1 | `tab:subpix_vergleich` | Pixel- gegen Subpixel-Ecken, Deckenkamera | `subpix_vergleich_layer1.tex` | `Rauschen/tabelle_positionsrauschen.py` | `Rauschen/csv/kamerapose_layer1.csv`, `modulposition_layer1.csv` |

## Nicht aus diesen Skripten

Von anderen Teammitgliedern erstellt und nicht hier erzeugt: Lichttest-Abbildungen (`Lichttest/`, hochgeladen von
NobbisCode), Verdeckungstest, Linealtest und `tag_positionen.pdf`. Werte im Text ohne eigene Abbildung
(z. B. Ablage direkt auf dem Tag) stehen mit Skript und CSV in den `%`-Quellkommentaren der Thesis.
