"""Handrechnungen auf dem Gang mit vier Feldern: Befehlsschlange, Vorausschau, exakte Werte, ein Lernschritt der Spur.

Zahlen: Schritt −1, der Schritt ins Ziel netto +9, Abzinsung 0,99."""

import numpy as np
import pytest

import rw_welt
import tzl_bewertung as B
import tzl_kern as K
from tzl_welt import KEIN, befehle, naechster_befehl, schlange_leer, schlange_weiter

OST, WEST = rw_welt.OST, rw_welt.WEST


def test_befehlsschlange():
    b = schlange_leer(3)
    assert befehle(b, 3) == [KEIN, KEIN, KEIN]
    b = schlange_weiter(b, OST, 3)
    assert befehle(b, 3) == [KEIN, KEIN, OST]                   # der neue Befehl steht hinten
    b = schlange_weiter(schlange_weiter(b, WEST, 3), OST, 3)
    assert befehle(b, 3) == [OST, WEST, OST] and naechster_befehl(b) == OST


def test_vorausschau_wendet_die_befehle_der_reihe_nach_an(gang):
    A = gang(2)
    b = schlange_weiter(schlange_weiter(schlange_leer(2), OST, 2), OST, 2)
    assert A.vorausschau(np.array([0]), np.array([b]), A.welt.bewegung)[0] == 2
    b = schlange_weiter(schlange_weiter(schlange_leer(2), OST, 2), WEST, 2)
    assert A.vorausschau(np.array([0]), np.array([b]), A.welt.bewegung)[0] == 0
    assert A.vorausschau(np.array([1]), np.array([schlange_leer(2)]), A.welt.bewegung)[0] == 1      # leer: er bleibt stehen


def test_wert_ohne_totzeit(gang):
    A = gang(0)
    immer_ost = np.full((A.S, A.B), OST)
    erwartet = -1 + 0.99 * -1 + 0.99 ** 2 * 9                   # drei Schritte, der dritte ins Ziel
    assert B.wert(A, immer_ost) == pytest.approx(erwartet, abs=1e-12)
    assert B.optimum(A)[0] == pytest.approx(erwartet, abs=1e-12)


@pytest.mark.parametrize("d", [1, 2, 3])
def test_mit_totzeit_steht_er_zuerst_d_schritte(gang, d):
    """Am Start ist nichts unterwegs: d Schritte Abzug ohne Bewegung, danach wie ohne Totzeit; auf dem Gang schadet „immer Osten“ nicht."""
    A = gang(d)
    immer_ost = np.full((A.S, A.B), OST)
    ohne = -1 + 0.99 * -1 + 0.99 ** 2 * 9
    erwartet = sum(-1 * 0.99 ** t for t in range(d)) + 0.99 ** d * ohne
    assert B.wert(A, immer_ost) == pytest.approx(erwartet, abs=1e-9)              # iterativ gelöst
    assert B.wert_und_ankunft(A, immer_ost, d + 2)[1] == 0.0 and B.wert_und_ankunft(A, immer_ost, d + 3)[1] == 1.0


def test_zufaellige_befehle_sind_schlechter_als_das_beste(gang):
    A = gang(1, p=0.1)
    assert B.zufall(A) < B.optimum(A)[0]
    assert B.rueckstand(B.optimum(A)[0], B.optimum(A)[0], B.zufall(A)) == 0.0
    assert B.rueckstand(B.zufall(A), B.optimum(A)[0], B.zufall(A)) == 1.0


def test_spur_gibt_den_fehler_mit_abklingendem_gewicht_weiter():
    Q = np.zeros((1, 3, 4))
    spur = K.Spur(1, gamma=0.99, lam=0.8, alpha=0.1)
    ja = np.array([True])
    spur.anwenden(Q, ja, np.array([0]), np.array([1]), np.array([10.0]))        # erster Eintrag: 0,1 * 10
    assert Q[0, 0, 1] == pytest.approx(1.0)
    spur.anwenden(Q, ja, np.array([1]), np.array([2]), np.array([20.0]))        # Fehler 20: neu ganz, alt mit 0,99 * 0,8
    assert Q[0, 1, 2] == pytest.approx(2.0)
    assert Q[0, 0, 1] == pytest.approx(1.0 + 0.1 * 20 * 0.99 * 0.8)


def test_ersetzende_spur_zaehlt_ein_wiederbesuchtes_paar_einmal():
    Q = np.zeros((1, 2, 4))
    spur = K.Spur(1, gamma=0.99, lam=0.8, alpha=0.1)
    ja = np.array([True])
    for _ in range(3):
        spur.anwenden(Q, ja, np.array([0]), np.array([0]), Q[:, 0, 0] + 10.0)   # jedes Mal Fehler 10
    assert Q[0, 0, 0] == pytest.approx(3.0)                                     # je Besuch 0,1 * 10, kein Aufschaukeln


def test_wahl_und_gleichstand():
    q = np.array([[1.0, 2.0, 2.0, 0.0]])
    u = np.array([[0.1, 0.2, 0.9, 0.5]])
    assert K.waehle(q, u, np.array([0.5]), np.array([3]), eps=0.1)[0] == 2       # unter den besten entscheidet der größte Wurf
    assert K.waehle(q, u, np.array([0.05]), np.array([3]), eps=0.1)[0] == 3      # zufälliger Befehl


def test_modell_merkt_sich_die_haeufigste_folgezelle():
    m = K.Modell(1, 3)
    ja = np.array([True])
    assert m.folge[0, 0, 1] == 0                                                 # anfangs: stehen bleiben
    m.beobachten(ja, np.array([0]), np.array([1]), np.array([1]))
    m.beobachten(ja, np.array([0]), np.array([1]), np.array([2]))
    assert m.folge[0, 0, 1] == 1                                                 # Gleichstand: es bleibt beim Ersten
    m.beobachten(ja, np.array([0]), np.array([1]), np.array([2]))
    assert m.folge[0, 0, 1] == 2
    m.beobachten(np.array([False]), np.array([0]), np.array([1]), np.array([1]))
    assert m.folge[0, 0, 1] == 2                                                 # ohne wirkenden Befehl keine Beobachtung
