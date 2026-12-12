"""Absolutgenauigkeit der Modullage (Messreihe 07.12.2026, Lasermessung Sven).

Liest messdaten/Absolutgenauigkeit_Tag3.csv (Semikolon, Dezimalkomma; erstellt von Sven aus den Lasermessungen und den
Exporten tag-positionen_*.json des Frontends) und schreibt csv/absolutgenauigkeit.csv mit genau den Spalten, die die
Tabelle nutzt, sowie csv/absolutgenauigkeit_quellen.csv (Datei, Bytes, sha256).

Je Tischlage: Sollposition von Tag 3 aus dem Laser (Tischmitte aus zwei Eckpunkten P1/P2 plus Tag-Lage im Tisch),
gemessene Position mit Layer 1 und Layer 2 (je eine Messung) und deren Abweichung. Die Diagonale P1-P2 ist für alle
Lagen derselbe Tisch und dient als Konsistenzprüfung der Lasermessung selbst.
"""
import os
import csv
import hashlib
from pathlib import Path

HIER = Path(__file__).resolve().parent
MESSDATEN = Path(os.environ.get("ADP_MESSDATEN", "~/ADP/messdaten")).expanduser()
QUELLE = MESSDATEN / "Absolutgenauigkeit_Tag3.csv"
SPALTEN = ["Versuch", "Diagonale_mm", "Tag3_Soll_x_mm", "Tag3_Soll_y_mm",
           "L1_dx_mm", "L1_dy_mm", "L1_Fehler_mm", "L1_dDrehung_deg",
           "L2_dx_mm", "L2_dy_mm", "L2_Fehler_mm", "L2_dDrehung_deg", "Hinweis"]


def zahl(s):
    return s if s == "" else str(float(s.replace(",", ".")))


def main():
    with open(QUELLE, newline="", encoding="utf-8-sig") as f:
        zeilen = list(csv.DictReader(f, delimiter=";"))
    out = HIER / "csv"
    out.mkdir(exist_ok=True)
    with open(out / "absolutgenauigkeit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([s.lower() for s in SPALTEN])
        for z in zeilen:
            w.writerow([z[s] if s in ("Versuch", "Hinweis") else zahl(z[s]) for s in SPALTEN])
    daten = QUELLE.read_bytes()
    with open(out / "absolutgenauigkeit_quellen.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["datei", "bytes", "sha256"])
        w.writerow([QUELLE.relative_to(MESSDATEN).as_posix(), len(daten), hashlib.sha256(daten).hexdigest()])
    print(f"{len(zeilen)} Tischlagen -> {out / 'absolutgenauigkeit.csv'}")


if __name__ == "__main__":
    main()
