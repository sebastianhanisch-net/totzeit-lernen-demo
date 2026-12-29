"""Zweiter Rechenweg ohne Vektorrechnung: Wertiteration über Wörterbücher und SARSA(λ) mit einer Liste als Spur, ein Lauf nach dem anderen.

Gemeinsam mit dem Kern sind nur das Lager, die Zufallsströme und die Rutschregel."""

from collections import deque

import numpy as np
import pytest

import rw_logdaten as ld
import rw_rng as rng
import tzl_bewertung as B
import tzl_constants as C
import tzl_kern as K
from rw_welt import rutsch_richtung
from tzl_welt import KEIN, Aufgabe

TOL = 1e-9


def schlange_als_zahl(schlange):
    return sum(befehl * 5 ** i for i, befehl in enumerate(schlange))


def schritt(A, s, schlange, a):
    """[(Wahrscheinlichkeit, Folgefeld, Folgeschlange, Belohnung, am Ziel)]."""
    w = A.welt
    e, neu = (schlange[0], schlange[1:] + (a,)) if A.d else (a, ())
    if e == KEIN:
        return [(1.0, s, neu, A.inst.bel.schritt, False)]
    return [(w.W[e, r], int(w.bewegung[s, r]), neu, float(A.inst.Rtab[s, r]), bool(A.ende[w.bewegung[s, r]])) for r in range(4) if w.W[e, r] > 0]


def wertiteration(A, politik=None):
    """Werte je (Feld, Schlange); ohne `politik` das Optimum."""
    schlangen = [()]
    for _ in range(A.d):
        schlangen = [s + (a,) for s in schlangen for a in range(5)]
    zustaende = [(s, q) for s in range(A.S) if not A.ende[s] for q in schlangen]
    uebergaenge = {z: [schritt(A, z[0], z[1], a) for a in range(4)] for z in zustaende}
    V = dict.fromkeys(zustaende, 0.0)
    while True:
        groesste = 0.0
        for z in zustaende:
            werte = [sum(p * (r + (0.0 if ende else A.gamma * V[(s2, q2)])) for p, s2, q2, r, ende in uebergaenge[z][a]) for a in range(4)]
            neu = max(werte) if politik is None else werte[politik[z[0], schlange_als_zahl(z[1])]]
            groesste = max(groesste, abs(neu - V[z]))
            V[z] = neu
        if groesste < 1e-11:
            return V[(A.welt.start, (KEIN,) * A.d)]


@pytest.mark.parametrize("d", [1, 2])
def test_optimum_und_bewertung(d):
    A = Aufgabe(503, d, 0.1)
    v_opt, pi = B.optimum(A)
    assert wertiteration(A) == pytest.approx(v_opt, abs=1e-8)
    assert wertiteration(A, pi) == pytest.approx(v_opt, abs=1e-8)
    gelernt = K.lernen(A, "ignorieren", 1, (2000,))[2000][0]
    assert wertiteration(A, gelernt) == pytest.approx(B.wert(A, gelernt), abs=1e-8)


def schlicht(A, verfahren, lauf, punkte):
    w, d, schritte = A.welt, A.d, max(punkte)
    zz = np.arange(schritte, dtype=np.uint64)
    seed = C.SEED_LERNEN
    u_eps = rng.uniform(seed, rng.STROM_ERKUNDEN, np.uint64(lauf), zz)
    a_rnd = rng.ganzzahl(seed, rng.STROM_ZUFALLSAKTION, np.uint64(lauf), zz, 4)
    u_rut = rng.uniform(seed, rng.STROM_RUTSCHEN, np.uint64(lauf), zz)
    u_tie = rng.uniform(seed, rng.STROM_TIEBREAK, np.uint64(lauf), zz[:, None] * np.uint64(4) + np.arange(4, dtype=np.uint64))
    laenge = int(np.ceil(np.log(0.001) / np.log(A.gamma * C.LAMBDA)))
    Q, spur, modell, zaehler = {}, deque(maxlen=laenge), {}, {}

    def zeile(x):
        return Q.setdefault(x, [C.Q0] * 4)

    def anwenden(ziel, x, k):
        delta = ziel - zeile(x)[k]
        for eintrag in spur:
            if eintrag[0] == x and eintrag[1] == k:
                eintrag[2] = 0.0
            eintrag[2] *= A.gamma * C.LAMBDA
        spur.append([x, k, 1.0])
        for y, j, g in spur:
            zeile(y)[j] += (C.ALPHA * delta) * g

    def vorausschau(s, schlange):
        for befehl in schlange:
            if befehl != KEIN and not A.ende[s]:
                s = modell.get((s, befehl), s)
        return s

    def politik():
        prio = ld.prioritaet(A.inst, 7 * w.seed + 1)
        folgen = [tuple((b // 5 ** i) % 5 for i in range(d)) for b in range(A.B)]
        if verfahren == "merken":
            tab = np.array([[zeile((s, q)) for q in folgen] for s in range(A.S)])
            return ld.politik_aus_q(tab.reshape(A.S * A.B, 4), np.repeat(prio, A.B, axis=0)).reshape(A.S, A.B)
        g = ld.politik_aus_q(np.array([zeile(s) for s in range(A.S)]), prio)
        if verfahren == "vorausrechnen":
            return np.array([[g[vorausschau(s, q)] for q in folgen] for s in range(A.S)])
        return np.repeat(g[:, None], A.B, axis=1)

    s, schlange, t_ep, vorher, aus = w.start, (KEIN,) * d, 0, None, {}
    for t in range(schritte):
        sicht = vorausschau(s, schlange) if verfahren == "vorausrechnen" else (s, schlange) if verfahren == "merken" else s
        q = zeile(sicht)
        beste = [i for i in range(4) if q[i] >= max(q) - TOL]
        a = int(a_rnd[t]) if u_eps[t] < C.EPS else max(beste, key=lambda i: (u_tie[t, i], -i))
        e = schlange[0] if d else a
        if e == KEIN:
            s2, r = s, A.inst.bel.schritt
        else:
            richtung = int(rutsch_richtung(np.array([e]), np.array([u_rut[t]]), w.p, w.rutschen)[0])
            s2, r = int(w.bewegung[s, richtung]), float(A.inst.Rtab[s, richtung])
        if verfahren == "merken":
            paar = ((s, schlange), a)
        elif verfahren == "ignorieren":
            paar = (s, a)
        else:
            paar = (s, int(e)) if e != KEIN else None
        if paar is not None:
            if vorher is not None:
                anwenden(vorher[2] + A.gamma * zeile(paar[0])[paar[1]], vorher[0], vorher[1])
            vorher = (paar[0], paar[1], r)
        if verfahren == "vorausrechnen" and e != KEIN:
            zaehler[(s, e, s2)] = zaehler.get((s, e, s2), 0) + 1
            if zaehler[(s, e, s2)] > zaehler.get((s, e, modell.get((s, e), s)), 0):
                modell[(s, e)] = s2
        neue_schlange = schlange[1:] + (a,) if d else ()
        am_ziel = bool(A.ende[s2])
        t_ep += 1
        fertig = am_ziel or t_ep >= C.EPISODE
        if am_ziel and vorher is not None:
            anwenden(vorher[2], vorher[0], vorher[1])
        elif fertig and vorher is not None:
            anwenden(vorher[2] + A.gamma * max(zeile((s2, neue_schlange) if verfahren == "merken" else s2)), vorher[0], vorher[1])
        if fertig:
            spur.clear()
            vorher, s, schlange, t_ep = None, w.start, (KEIN,) * d, 0
        else:
            s, schlange = s2, neue_schlange
        if t + 1 in punkte:
            aus[t + 1] = politik()
    return aus


@pytest.mark.parametrize("verfahren", K.VERFAHREN)
@pytest.mark.parametrize("d", [0, 2])
def test_lernkern_gegen_die_schlichte_fassung(verfahren, d):
    A = Aufgabe(500, d, 0.1)
    punkte = (1000, 4000)
    kern = K.lernen(A, verfahren, 2, punkte)
    ref = schlicht(A, verfahren, 1, punkte)
    for p in punkte:
        assert np.array_equal(ref[p], kern[p][1]), p
