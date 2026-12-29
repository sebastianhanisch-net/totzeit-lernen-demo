"""Gibt alle Zahlen und Tabellen für README und Aussagentests aus daten/tzl_daten.npz aus.

Aufruf:  python tools/zahlen.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402

import tzl_constants as C  # noqa: E402
import tzl_evaluation as E  # noqa: E402

z = E.zahl


def main():
    d = E.lade()
    print("typisch", E.typisches_labyrinth(), "| ignorieren am besten", E.ignorieren_extrem(False), "| am schlechtesten", E.ignorieren_extrem(True))
    print("bester Wert am Start je Totzeit:", [z(E.bester_wert(k), 2) for k in C.TOTZEITEN])
    print("\nTabelle je Totzeit: Umgang | unter Schwelle ab | früh | Ende | Ankunft Ende | gescheitert")
    for dd in C.TOTZEITEN:
        for k, zeile in enumerate(E.tabelle(dd)):
            ab, frueh, ende, ankunft, schlecht = zeile
            print(f"| {dd} | {C.UMGANG_NAME[k]} | {'nicht' if ab is None else E.tausend(ab)} | {z(frueh)} | {z(ende)} | {E.von_100(ankunft)} | {E.von_100(schlecht)} |")
    for schritt in (C.FRUEH, C.SCHRITTE):
        print(f"\nZählungen nach {schritt}")
        for dd in (1, 2, 3):
            print(dd, E.zaehlungen(dd, schritt))
    print("\nVarianten: Name | d | Schritt | (Rückstand, Ankunft) je Umgang")
    for name in ("startwert_0", "klein", "spur_95"):
        for dd in (1, 2, 3):
            for schritt in (C.FRUEH, C.SCHRITTE):
                werte = [E.variante(name, dd, u, schritt) for u in ("ignorieren", "vorausrechnen", "merken")]
                print(name, dd, schritt, " ".join(f"{z(g, 3)}/{E.von_100(a)}" for g, a in werte))
    for dd in (1, 2, 3):
        print("gutschreiben", dd, [z(E.variante("gutschreiben", dd, "gutschreiben", s)[0], 3) for s in (C.FRUEH, C.SCHRITTE)])
    print("\nVolles Wissen: p | d | Politik | Rückstand | Ankunft")
    for p in (0.0, 0.1, 0.3):
        for dd in C.TOTZEITEN:
            for k in ("ignorieren", "warten", "vorausrechnen"):
                gap, an = E.volles_wissen(dd, p, k)
                print(p, dd, k, z(gap, 3), E.von_100(an))
    print("\nLange Läufe:", [(p, z(m, 3), z(g, 3)) for p, m, g in E.lange_laeufe()])
    print("Zellen:", {lab: E.zellen(lab) for lab in (C.DEFAULT_LAB, C.LAB_LEICHT, C.LAB_SCHWER)},
          "| Spanne", min(E.zellen(x) for x in C.LABYRINTHE), max(E.zellen(x) for x in C.LABYRINTHE))
    print("\nAlle Messpunkte, Mittel über die Labyrinthe (ignorieren, vorausrechnen, merken):")
    for dd in C.TOTZEITEN:
        m = E.mittel_ueber_labyrinthe(dd)
        print(dd, [(int(p), *[z(x, 3) for x in m[:, i]]) for i, p in enumerate(d["punkte"])])
    print("\nStreuung über die Labyrinthe (Median, 10 %, 90 %) nach früh und am Ende:")
    for dd in (1, 2, 3):
        for k in range(3):
            for schritt in (C.FRUEH, C.SCHRITTE):
                w = d["median"][:, dd, k, E._punkt(schritt)]
                print(dd, C.UMGANG_NAME[k], schritt, z(np.median(w)), z(np.quantile(w, 0.1)), z(np.quantile(w, 0.9)))
    for lab in (C.DEFAULT_LAB, C.LAB_LEICHT, C.LAB_SCHWER):
        for dd in (1, 2, 3):
            f = E.fall(E.Settings(dd, lab))
            print("Fall", lab, dd, "früh", [z(x) for x in f.frueh], "Ende", [z(x) for x in f.ende], "Ankunft", [E.von_100(x) for x in f.ankunft])


if __name__ == "__main__":
    main()
