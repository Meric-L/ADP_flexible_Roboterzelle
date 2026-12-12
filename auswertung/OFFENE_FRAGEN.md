# Offene Fragen zu Messungen

Fragen, die vor einer Auswertung geklärt werden müssen. Bitte direkt hier beantworten (unter der Frage) und committen.

## Lasermessung Reihe 11 (an Sven, 28.11.2026)

Dateien: `messdaten/02_use_case_reihen/main_use-case/reihe_011/messwerte_2.csv` (Abstände von P zu A, B, C, D, x1, x2),
`.../reihe_011/p_positionen_2.csv` (daraus berechnete Lage von P, Bezug A = (0, 0)) und das Bild
`messdaten/02_use_case_reihen/main_use-case/reihe_001/Messaufbau.jpeg` („Messreihe 2“).
Die Lasermessung ist bis zur Klärung **nicht** in der Ausarbeitung.

1. **Was ist P physisch?** Welcher Punkt am Modul bzw. Tisch wurde angepeilt (Ablagepunkt/Tischmitte, ein Modul-Tag, eine Tischecke)? In welcher Höhe?
   Hinweis: P liegt nicht auf dem Tisch-Ursprung aus `reihe_011/README.md` (z. B. Pose 1: Tisch 1380/940 mm, P 1143,5/717,7 mm).
2. **Zuordnung Versuch → Pose:** Stimmt Versuch 1–5 = `pose1_v001-010` … `pose5_v041-050` (27.11.) und Versuch 6 (180° gedreht) = `r10_pose1_180grad_v075-086`? Gibt es für `r10_pose1_neu_v065-074` keine Lasermessung?
3. **Bezugspunkte:** Sind A, B, C, D die Welt-Tags 583, 584, 586, 585 (Tagmitte)? Was sind x1 und x2 (Hilfspunkte auf den Achsen bei 999,8 bzw. 998,1 mm)?
   Befund: Die Koordinaten von B, C, D passen zur Tagkarte (`config/tagmap.json`), wenn man das Laser-System um **−0,29° um A** dreht (Rest etwa 0,1 mm). Das Laser-System hat also eine etwas andere x-Achse als die Tagkarte. Wie wurde die x-Achse festgelegt (A → x1?), und ist die Tagkarte mit derselben Messung entstanden?
4. **Versuch 4:** Dort wurde angenommen, dass x1P und x2P vertauscht sind (193 = x2P, 1326,5 = x1P). Stimmt das?
5. **Messverfahren:** Welches Lasermessgerät (Modell, Genauigkeit ±2 mm?), von welchem Punkt am Gerät gemessen (Vorder-/Hinterkante), Lage aus mehreren Abständen per Ausgleich (Trilateration) berechnet? Mit welchem Skript/Tool?
6. **Ablage der Dateien:** Das Bild liegt in `reihe_001`, die Messwerte in `reihe_011`. Gehört beides zu Reihe 11? Was bedeutet „Messreihe 2“ (gibt es eine Messreihe 1)?

## Linealtest und Einmessen der Welt-Tags (an Sven)

- Linealtest (`messdaten/05_linealtest`, messung_001 bis 008): Welche Messungen sind gültig, welche Soll-Abstände hatte das Lineal? Mit welcher Kalibrierung der Deckenkamera (Messungen liefen mit `cam_ceiling@2026-10-28`, auf `main` ist inzwischen `cam_ceiling@2026-11-17` aktiv)?
- Einmessen der Welt-Tags (Tagkarte): Vorgehen und Messgerät für den Abschnitt Kalibrierbarkeit der Ausarbeitung.
