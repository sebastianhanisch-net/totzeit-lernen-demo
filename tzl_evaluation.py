"""Auswertung der vorgerechneten Kurven (daten/tzl_daten.npz): der gezeigte Fall, der Urteilssatz, Zählungen und Tabellen über alle Labyrinthe.

Kennzahl ist überall der Rückstand: 0 = das Beste, was bei dieser Totzeit möglich ist, 1 = so gut wie zufällige Befehle. Beim Rückstand zählt je Labyrinth der Median über die Läufe,
über die Labyrinthe das Mittel; Ankunft und gescheiterte Läufe sind Anteile über alle Läufe.
"""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import rw_welt
import tzl_constants as C

DATEI = Path(__file__).resolve().parent / "daten" / "tzl_daten.npz"
IGNORIEREN, VORAUS, MERKEN = 0, 1, 2


@dataclass(frozen=True)
class Settings:
    d: int = C.DEFAULT_D
    lab: int = C.DEFAULT_LAB


@dataclass(frozen=True)
class Fall:
    d: int
    lab: int
    punkte: np.ndarray          # Lernschritte
    kurven: np.ndarray          # (Umgänge, Punkte): Rückstand, Median über die Läufe
    frueh: np.ndarray           # Rückstand je Umgang nach C.FRUEH Schritten
    ende: np.ndarray            # Rückstand je Umgang nach C.SCHRITTE Schritten
    ankunft: np.ndarray         # Anteil der Fahrten je Umgang, die nach C.SCHRITTE Lernschritten in 64 Schritten ankommen (Mittel über die Läufe)


@lru_cache(maxsize=1)
def lade():
    with np.load(DATEI) as d:
        daten = {k: d[k] for k in d.files}
    for k in ("median", "mittel", "gescheitert", "ankunft"):
        daten[k] = daten[k].astype(float)
    return daten


def _punkt(schritt):
    return int(np.flatnonzero(lade()["punkte"] == schritt)[0])


def _lab(lab):
    return int(np.flatnonzero(lade()["labyrinthe"] == lab)[0])


def fall(s: Settings) -> Fall:
    d = lade()
    i = _lab(s.lab)
    kurven = d["median"][i, s.d]
    return Fall(s.d, s.lab, d["punkte"], kurven, kurven[:, _punkt(C.FRUEH)], kurven[:, _punkt(C.SCHRITTE)], d["ankunft"][i, s.d][:, _punkt(C.SCHRITTE)])


def zahl(x, stellen=2):
    text = f"{x:.{stellen}f}".replace(".", ",")
    if text.startswith("-"):
        text = text[1:] if set(text[1:]) <= {"0", ","} else "−" + text[1:]
    return text


def tausend(x):
    return f"{int(x):,}".replace(",", ".")


def von_100(anteil):
    return f"{int(round(100 * anteil))} von 100"


def urteil(f: Fall):
    """(Art der Meldung, Satz) aus den Zahlen des gezeigten Falls."""
    if f.d == 0:
        return "info", (f"**Ohne Totzeit sind die drei Umgänge dasselbe Verfahren.** Der Rückstand ist nach {tausend(C.FRUEH)} Schritten {zahl(f.frueh[VORAUS])}, "
                        f"nach {tausend(C.SCHRITTE)} {zahl(f.ende[VORAUS])}. Stellen Sie links eine Totzeit ein.")
    i, v, m = f.frueh
    if v <= min(i, m) + C.EGAL:
        art, satz = "success", (f"**Nach {tausend(C.FRUEH)} Schritten ist Vorausrechnen hier vorn oder gleichauf** "
                                f"(Rückstand {zahl(v)}, Ignorieren {zahl(i)}, Merken {zahl(m)}).")
    else:
        art, satz = "warning", (f"**Hier ist Vorausrechnen nach {tausend(C.FRUEH)} Schritten nicht vorn:** Rückstand {zahl(v)}, "
                                f"Ignorieren {zahl(i)}, Merken {zahl(m)}.")
    ie, ve, me = f.ende
    if me <= ve + C.EGAL:
        satz += f" Merken hat bis {tausend(C.SCHRITTE)} Schritte aufgeholt ({zahl(me)}" + (", besser als Vorausrechnen)." if me < ve - C.EGAL else ").")
    else:
        satz += f" Merken liegt auch nach {tausend(C.SCHRITTE)} Schritten noch bei {zahl(me)}."
    satz += (f" Mit Ignorieren kommt der Roboter nach {tausend(C.SCHRITTE)} Lernschritten in {von_100(f.ankunft[IGNORIEREN])} Fahrten an, "
             f"mit Vorausrechnen in {von_100(f.ankunft[VORAUS])}.")
    return art, satz


def mittel_ueber_labyrinthe(d):
    """(Umgänge, Punkte): Mittel über die Labyrinthe des Medians über die Läufe."""
    return lade()["median"][:, d].mean(axis=0)


def schritte_bis(d):
    """Je Umgang der erste Messpunkt, ab dem das Mittel über die Labyrinthe unter der Schwelle bleibt (None: in der Messlänge nie)."""
    punkte = lade()["punkte"]
    aus = []
    for kurve in mittel_ueber_labyrinthe(d):
        ab = None
        for i in range(len(punkte) - 1, -1, -1):
            if kurve[i] >= C.SCHWELLE:
                break
            ab = int(punkte[i])
        aus.append(ab)
    return aus


def zaehlungen(d, schritt):
    """In wie vielen Labyrinthen ist ein Umgang um mehr als EGAL besser als ein anderer (nach `schritt` Lernschritten)?"""
    werte = lade()["median"][:, d][:, :, _punkt(schritt)]
    i, v, m = werte[:, IGNORIEREN], werte[:, VORAUS], werte[:, MERKEN]
    return dict(labyrinthe=len(i), voraus_vor_ignorieren=int((v < i - C.EGAL).sum()), voraus_vor_merken=int((v < m - C.EGAL).sum()),
                merken_vor_ignorieren=int((m < i - C.EGAL).sum()), merken_vor_voraus=int((m < v - C.EGAL).sum()), merken_aufgeholt=int((m <= v + C.EGAL).sum()))


def tabelle(d):
    """Je Umgang: (unter der Schwelle ab, Rückstand früh, Rückstand am Ende, Ankunft am Ende, Anteil gescheiterter Läufe am Ende)."""
    daten = lade()
    bis = schritte_bis(d)
    kurven = mittel_ueber_labyrinthe(d)
    ende = _punkt(C.SCHRITTE)
    return [(bis[k], float(kurven[k, _punkt(C.FRUEH)]), float(kurven[k, ende]), float(daten["ankunft"][:, d, k, ende].mean()),
             float(daten["gescheitert"][:, d, k, ende].mean())) for k in range(3)]


def bester_wert(d):
    """Mittel über die Labyrinthe des besten Werts am Start bei Totzeit d (Schritt −1, Ziel +10, Abzinsung 0,99)."""
    return float(lade()["v_opt"][:, d].mean())


def variante(name, d, umgang, schritt):
    """(Rückstand, Ankunft) einer Variante, Mittel über die Labyrinthe (je Labyrinth Median über die Läufe)."""
    daten = lade()
    i = list(daten["var_namen"]).index(name)
    k = list(daten["var_umgaenge"]).index(umgang)
    j = list(daten["var_punkte"]).index(schritt)
    return float(daten["var_median"][i, :, d, k, j].mean()), float(daten["var_ankunft"][i, :, d, k, j].mean())


def volles_wissen(d, p, politik):
    """(Rückstand, Ankunft) mit vollem Wissen, Mittel über die Labyrinthe."""
    daten = lade()
    i = int(np.flatnonzero(np.isclose(daten["voll_p"], p))[0])
    k = list(daten["voll_politik"]).index(politik)
    werte = daten["voll"][:, d, i, k].mean(axis=0)
    return float(werte[0]), float(werte[1])


def lange_laeufe():
    """[(Lernschritte, Mittel über die Labyrinthe, größtes Labyrinth)] für „merken“ bei Totzeit 3."""
    daten = lade()
    return [(int(p), float(daten["lang"][:, j].mean()), float(daten["lang"][:, j].max())) for j, p in enumerate(daten["lang_punkte"])]


def zellen(lab):
    """Zahl der vom Start erreichbaren Zellen eines Labyrinths."""
    return rw_welt.neue_welt(8, seed=lab, p=C.P_RUTSCHEN).n


def _je_labyrinth():
    """(Labyrinthe, Totzeiten 1..3, Umgänge, 2): Rückstand nach FRUEH und am Ende."""
    return lade()["median"][:, 1:][:, :, :, [_punkt(C.FRUEH), _punkt(C.SCHRITTE)]]


def typisches_labyrinth():
    """Das Labyrinth, dessen Rückstände (alle Totzeiten 1 bis 3, alle Umgänge, früh und am Ende) in Summe am nächsten am Median aller Labyrinthe liegen."""
    werte = _je_labyrinth()
    abstand = np.abs(werte - np.median(werte, axis=0)).sum(axis=(1, 2, 3))
    return int(lade()["labyrinthe"][int(abstand.argmin())])


def ignorieren_extrem(groesstes):
    """Das Labyrinth, in dem „ignorieren“ bei der voreingestellten Totzeit am Ende den größten bzw. kleinsten Rückstand hat."""
    werte = lade()["median"][:, C.DEFAULT_D, IGNORIEREN, _punkt(C.SCHRITTE)]
    return int(lade()["labyrinthe"][int(werte.argmax() if groesstes else werte.argmin())])
