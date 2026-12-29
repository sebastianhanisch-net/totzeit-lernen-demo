"""Eigenschaften des Lernkerns: Läufe unabhängig, ohne Totzeit drei gleiche Umgänge, Blockgröße ohne Wirkung, ohne Rutschen exakt."""

import numpy as np
import pytest

import tzl_bewertung as B
import tzl_kern as K
from tzl_welt import Aufgabe

PUNKTE = (1000, 3000)


@pytest.fixture(scope="module")
def aufgabe():
    return Aufgabe(500, 2, 0.1)


@pytest.mark.parametrize("verfahren", K.VERFAHREN)
def test_ein_lauf_haengt_nicht_von_den_anderen_ab(aufgabe, verfahren):
    allein = K.lernen(aufgabe, verfahren, 1, PUNKTE, erster_lauf=2)
    zusammen = K.lernen(aufgabe, verfahren, 4, PUNKTE)
    for p in PUNKTE:
        assert np.array_equal(allein[p][0], zusammen[p][2]), p


def test_ohne_totzeit_sind_alle_umgaenge_dasselbe():
    A = Aufgabe(501, 0, 0.1)
    ergebnisse = [K.lernen(A, v, 3, PUNKTE) for v in K.VERFAHREN]
    for p in PUNKTE:
        for erg in ergebnisse[1:]:
            assert all(np.array_equal(a, b) for a, b in zip(ergebnisse[0][p], erg[p]))


def test_die_blockgroesse_aendert_nichts(aufgabe, monkeypatch):
    ref = K.lernen(aufgabe, "vorausrechnen", 2, (1500,))[1500]
    monkeypatch.setattr(K, "BLOCK", 137)
    neu = K.lernen(aufgabe, "vorausrechnen", 2, (1500,))[1500]
    assert all(np.array_equal(a, b) for a, b in zip(ref, neu))


@pytest.mark.parametrize("d", [1, 2, 3])
def test_ohne_rutschen_ist_vorausrechnen_mit_richtigem_plan_exakt_optimal(d):
    """Walsh u. a. (2007), Korollar 1 (dort für verspätete Beobachtung), hier für verspätete Befehle nachgerechnet."""
    A = Aufgabe(500, d, 0.0)
    politik = A.inst.pistar[A.vorausschau(A.s, A.b, A.welt.bewegung)].reshape(A.S, A.B)
    assert B.wert(A, politik) == pytest.approx(B.optimum(A)[0], abs=1e-9)


def test_rueckstand_liegt_nicht_unter_null(aufgabe):
    v_opt, v_zuf = B.optimum(aufgabe)[0], B.zufall(aufgabe)
    for verfahren in K.VERFAHREN:
        for pi in K.lernen(aufgabe, verfahren, 3, (3000,))[3000]:
            assert B.rueckstand(B.wert(aufgabe, pi), v_opt, v_zuf) >= -1e-9


def test_unbekanntes_verfahren(aufgabe):
    with pytest.raises(ValueError):
        K.lernen(aufgabe, "gibtsnicht", 1, (10,))
