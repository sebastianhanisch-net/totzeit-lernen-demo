"""Rechnet alle Kurven und Vergleichszahlen der Demo vor und schreibt daten/tzl_daten.npz.

Aufruf:  python tzl_erzeugen.py [--prozesse 12] [--zwischenstand DATEI]

Mit --zwischenstand wird jede fertige Teilrechnung sofort gesichert; ein abgebrochener Lauf macht beim nächsten Aufruf dort weiter. Die Datei gilt nur für unveränderte
Einstellungen und kann danach gelöscht werden.

haupt   30 Labyrinthe, Totzeit 0 bis 3, drei Umgänge, je 40 Läufe, 28 Messpunkte bis 100.000 Schritte
varianten dieselben Labyrinthe, je 10 Läufe, nach 20.000 und 100.000 Schritten: andere Einstellungen und „gutschreiben“
voll     mit vollem Wissen (kein Lernen): was die Totzeit kostet, bei Rutschen 0, 0,1 und 0,3
lang     „merken“ bei Totzeit 3 bis 1.000.000 Schritte (Labyrinthe 500 bis 509, je 5 Läufe)
"""

import argparse
import os
import pickle
import time
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import numpy as np

import tzl_bewertung as B
import tzl_constants as C
import tzl_kern as K
from tzl_welt import KEIN, Aufgabe

DATEI = Path(__file__).resolve().parent / "daten" / "tzl_daten.npz"
UMGAENGE = ("ignorieren", "vorausrechnen", "merken")
VARIANTEN = {                                   # Name: (Umgänge, abweichende Einstellungen)
    "startwert_0": (UMGAENGE, {"q0": 0.0}),
    "klein": (UMGAENGE, {"alpha": 0.02, "eps": 0.02}),
    "spur_95": (UMGAENGE, {"lam": 0.95}),
    "gutschreiben": (("gutschreiben",), {}),
}
VAR_PUNKTE = (C.FRUEH, C.SCHRITTE)
VAR_LAEUFE = 10
SCHLECHT = 0.1                                  # ein Lauf mit größerem Rückstand zählt als gescheitert
VOLL_P = (0.0, 0.1, 0.3)
VOLL_POLITIK = ("ignorieren", "warten", "vorausrechnen")
LANG_LABS = tuple(range(500, 510))
LANG_PUNKTE = (100000, 200000, 400000, 700000, 1000000)
LANG_LAEUFE = 5


def messen(lab, d, verfahren, laeufe, punkte, p=C.P_RUTSCHEN, **einstellungen):
    """(Rückstand, Ankunft) je Messpunkt und Lauf, außerdem (V*, Wert der Zufallsbefehle)."""
    A = Aufgabe(lab, d, p)
    v_opt, _ = B.optimum(A)
    v_zuf = B.zufall(A)
    pis = K.lernen(A, verfahren, laeufe, punkte, **einstellungen)
    gemerkt = {}
    gap, an = np.zeros((len(punkte), laeufe)), np.zeros((len(punkte), laeufe))
    for i, punkt in enumerate(punkte):
        for lauf, pi in enumerate(pis[punkt]):
            schluessel = pi.tobytes()
            if schluessel not in gemerkt:
                wert, ankunft = B.wert_und_ankunft(A, pi, C.EPISODE)
                gemerkt[schluessel] = (B.rueckstand(wert, v_opt, v_zuf), ankunft)
            gap[i, lauf], an[i, lauf] = gemerkt[schluessel]
    return gap, an, v_opt, v_zuf


def auftrag(j):
    art, lab, d, name = j
    if art == "haupt":
        gap, an, v_opt, v_zuf = messen(lab, d, name, C.LAEUFE, C.PUNKTE)
        return j, (gap.mean(axis=1), np.median(gap, axis=1), (gap > SCHLECHT).mean(axis=1), an.mean(axis=1), v_opt, v_zuf)
    if art == "variante":
        variante, verfahren = name
        gap, an, _, _ = messen(lab, d, verfahren, VAR_LAEUFE, VAR_PUNKTE, **VARIANTEN[variante][1])
        return j, (gap.mean(axis=1), np.median(gap, axis=1), an.mean(axis=1))
    if art == "lang":
        gap, _, _, _ = messen(lab, d, name, LANG_LAEUFE, LANG_PUNKTE)
        return j, gap.mean(axis=1)
    return j, voll(lab, d)


def voll(lab, d):
    """Mit vollem Wissen: (p, Politik) -> (Rückstand, Ankunft), dazu V* je p."""
    werte, v = np.zeros((len(VOLL_P), len(VOLL_POLITIK), 2)), np.zeros(len(VOLL_P))
    for i, p in enumerate(VOLL_P):
        A = Aufgabe(lab, d, p)
        v_opt, _ = B.optimum(A)
        v_zuf = B.zufall(A)
        v[i] = v_opt
        pistar = A.inst.pistar
        warten = np.full((A.S, A.B), KEIN)              # nur befehlen, wenn nichts unterwegs ist
        warten[:, A.leer] = pistar
        politiken = (np.repeat(pistar[:, None], A.B, axis=1), warten, pistar[A.vorausschau(A.s, A.b, A.welt.bewegung)].reshape(A.S, A.B))
        for k, pi in enumerate(politiken):
            wert, ankunft = B.wert_und_ankunft(A, pi, C.EPISODE)
            werte[i, k] = B.rueckstand(wert, v_opt, v_zuf), ankunft
    return werte, v


def auftraege():
    """Alle Teilrechnungen. Bei Totzeit 0 sind die drei Umgänge dasselbe Verfahren: gerechnet wird nur „merken“."""
    lang = [("lang", lab, 3, "merken") for lab in LANG_LABS]
    haupt = [("haupt", lab, d, v) for lab in C.LABYRINTHE for d in C.TOTZEITEN for v in (UMGAENGE if d else ("merken",))]
    var = [("variante", lab, d, (name, v)) for name, (umgaenge, _) in VARIANTEN.items() for lab in C.LABYRINTHE
           for d in C.TOTZEITEN if d for v in umgaenge]
    voll_ = [("voll", lab, d, "") for lab in C.LABYRINTHE for d in C.TOTZEITEN]
    return haupt + lang + var + voll_


def sammeln(ergebnisse):
    """Die Einzelergebnisse in Felder mit den Achsen (Labyrinth, Totzeit, Umgang, Messpunkt) einsortieren."""
    labs, ds, ps = len(C.LABYRINTHE), len(C.TOTZEITEN), len(C.PUNKTE)
    haupt = {k: np.zeros((labs, ds, len(UMGAENGE), ps), dtype=np.float32) for k in ("mittel", "median", "gescheitert", "ankunft")}
    v_opt, v_zuf = np.zeros((labs, ds)), np.zeros((labs, ds))
    var = {k: np.zeros((len(VARIANTEN), labs, ds, 4, len(VAR_PUNKTE)), dtype=np.float32) for k in ("var_mittel", "var_median", "var_ankunft")}
    var_namen = list(VARIANTEN)
    alle = UMGAENGE + ("gutschreiben",)
    lang = np.zeros((len(LANG_LABS), len(LANG_PUNKTE)), dtype=np.float32)
    voll_werte, voll_v = np.zeros((labs, ds, len(VOLL_P), len(VOLL_POLITIK), 2), dtype=np.float32), np.zeros((labs, ds, len(VOLL_P)))
    for (art, lab, d, name), aus in ergebnisse:
        i = C.LABYRINTHE.index(lab) if art != "lang" else LANG_LABS.index(lab)
        if art == "haupt":
            mittel, median, gescheitert, an, vo, vz = aus
            for k in (range(len(UMGAENGE)) if d == 0 else (UMGAENGE.index(name),)):
                haupt["mittel"][i, d, k], haupt["median"][i, d, k] = mittel, median
                haupt["gescheitert"][i, d, k], haupt["ankunft"][i, d, k] = gescheitert, an
            v_opt[i, d], v_zuf[i, d] = vo, vz
        elif art == "variante":
            z = (var_namen.index(name[0]), i, d, alle.index(name[1]))
            var["var_mittel"][z], var["var_median"][z], var["var_ankunft"][z] = aus
        elif art == "lang":
            lang[i] = aus
        else:
            voll_werte[i, d], voll_v[i, d] = aus
    return dict(labyrinthe=np.array(C.LABYRINTHE), totzeiten=np.array(C.TOTZEITEN), punkte=np.array(C.PUNKTE), v_opt=v_opt, v_zufall=v_zuf,
                umgaenge=np.array(UMGAENGE), var_namen=np.array(var_namen), var_umgaenge=np.array(alle), var_punkte=np.array(VAR_PUNKTE),
                lang=lang, lang_punkte=np.array(LANG_PUNKTE), lang_labs=np.array(LANG_LABS), voll=voll_werte, voll_v=voll_v,
                voll_p=np.array(VOLL_P), voll_politik=np.array(VOLL_POLITIK), laeufe=C.LAEUFE, var_laeufe=VAR_LAEUFE, q0=C.Q0, **haupt, **var)


def laden(pfad):
    """Schon gesicherte Teilergebnisse; ein beim Abbruch halb geschriebener letzter Eintrag wird verworfen."""
    fertig, ende = [], 0
    if pfad and pfad.exists():
        with open(pfad, "rb") as f:
            while True:
                try:
                    fertig.append(pickle.load(f))
                    ende = f.tell()
                except (EOFError, pickle.UnpicklingError, ValueError):
                    break
        with open(pfad, "rb+") as f:
            f.truncate(ende)
    return fertig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prozesse", type=int, default=12)
    ap.add_argument("--zwischenstand", type=Path, default=None)
    a = ap.parse_args()
    jobs = auftraege()
    ergebnisse = laden(a.zwischenstand)
    fertig = {j for j, _ in ergebnisse}
    offen = [j for j in jobs if j not in fertig]
    print(f"{len(jobs)} Aufträge, {len(fertig)} schon gesichert", flush=True)
    t0 = time.time()
    with Pool(a.prozesse) as pool, open(a.zwischenstand or os.devnull, "ab") as sicherung:
        for i, erg in enumerate(pool.imap_unordered(auftrag, offen), len(fertig) + 1):
            ergebnisse.append(erg)
            pickle.dump(erg, sicherung)
            sicherung.flush()
            if i % 50 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)} nach {time.time() - t0:.0f} s", flush=True)
    DATEI.parent.mkdir(exist_ok=True)
    np.savez_compressed(DATEI, **sammeln(ergebnisse))
    print(f"geschrieben: {DATEI} ({DATEI.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
