"""Exakte Bewertung im wahren Problem (Zelle, Befehle unterwegs): Wert jeder Politik, Optimum, zufällige Befehle, Ankunftsquote.

Eine Politik ist hier immer eine Tabelle (Zellen, Schlangen) -> Richtung (oder KEIN = stehen bleiben). Keine Stichproben.
"""

import numpy as np
from scipy.sparse import csc_matrix, csr_matrix
from scipy.sparse.csgraph import breadth_first_order
from scipy.sparse.linalg import bicgstab, spsolve

from tzl_welt import KEIN, naechster_befehl, schlange_weiter


def uebergang(A, pi):
    """Übergangsmatrix (dünn besetzt) und erwartete Belohnung je Zustand unter der Politik pi (S, B)."""
    s, b, S, B, w = A.s, A.b, A.S, A.B, A.welt
    a = pi.reshape(-1)
    e = naechster_befehl(b) if A.d else a
    b2 = schlange_weiter(b, a, A.d) if A.d else b
    n = S * B
    zeile = np.arange(n)
    wirkt = (e != KEIN) & ~A.ende[s]
    steht = (e == KEIN) & ~A.ende[s]
    R = np.zeros(n)
    R[steht] = A.inst.bel.schritt
    rows, cols, vals = [zeile[steht]], [s[steht] * B + b2[steht]], [np.ones(steht.sum())]
    for richtung in range(4):
        pr = w.W[e[wirkt], richtung]
        ok = pr > 0
        idx = zeile[wirkt][ok]
        rows.append(idx)
        cols.append(w.bewegung[s[wirkt][ok], richtung] * B + b2[wirkt][ok])
        vals.append(pr[ok])
        np.add.at(R, idx, pr[ok] * A.inst.Rtab[s[wirkt][ok], richtung])
    P = csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    return P, R


def _loesen(A, P, R):
    n = len(R)
    eins = csc_matrix((np.ones(n), (np.arange(n), np.arange(n))), shape=(n, n))
    return spsolve(eins - A.gamma * P, R)


def start_index(A):
    return A.welt.start * A.B + A.leer


def werte(A, pi):
    """Wert jedes Zustands unter pi."""
    return _loesen(A, *uebergang(A, pi))


def wert(A, pi):
    """Wert am Start einer Fahrt."""
    return wert_und_ankunft(A, pi, 0)[0]


def wert_und_ankunft(A, pi, schritte):
    """(Wert am Start, Wahrscheinlichkeit, das Ziel innerhalb von `schritte` Schritten zu erreichen).

    Gerechnet wird nur über die Zustände, die unter pi vom Start aus überhaupt erreichbar sind: ebenso genau wie über alle, aber viel kleiner."""
    P, R = uebergang(A, pi)
    P = P.tocsr()
    erreicht = breadth_first_order(P, start_index(A), directed=True, return_predecessors=False)   # der Start steht vorn
    P = P[erreicht][:, erreicht]
    n = len(erreicht)
    eins = csr_matrix((np.ones(n), (np.arange(n), np.arange(n))), shape=(n, n))
    M = (eins - A.gamma * P).tocsr()
    loesung, fehlschlag = bicgstab(M, R[erreicht], rtol=1e-13, atol=0.0, maxiter=2000)          # bei Totzeit 3 deutlich schneller als die direkte Lösung
    if fehlschlag or np.abs(M @ loesung - R[erreicht]).max() > 1e-8:
        loesung = np.atleast_1d(spsolve(M.tocsc(), R[erreicht]))
    wert_start = float(loesung[0])
    PT = P.T.tocsr()
    v = np.zeros(n)
    v[0] = 1.0
    ziel = A.s[erreicht] == A.welt.ziel
    da = 0.0
    for _ in range(schritte):
        v = PT @ v
        da += v[ziel].sum()
        v[ziel] = 0.0
    return wert_start, float(da)


def optimum(A):
    """(Wert am Start, beste Politik) durch Politik-Iteration."""
    feste = [uebergang(A, np.full((A.S, A.B), a)) for a in range(4)]
    pi = np.zeros((A.S, A.B), dtype=np.int64)
    for _ in range(100):
        v = werte(A, pi)
        q = np.stack([R + A.gamma * (P @ v) for P, R in feste], axis=1).reshape(A.S, A.B, 4)
        alt = np.take_along_axis(q, pi[..., None], 2)[..., 0]
        neu = np.where(q.max(axis=2) > alt + 1e-9, q.argmax(axis=2), pi)
        if (neu == pi).all():
            return float(v[start_index(A)]), pi
        pi = neu
    raise RuntimeError("Politik-Iteration ohne Ende")


def zufall(A):
    """Wert am Start, wenn jede der vier Richtungen mit 1/4 befohlen wird."""
    teile = [uebergang(A, np.full((A.S, A.B), a)) for a in range(4)]
    P = sum(t[0] for t in teile) / 4.0
    R = sum(t[1] for t in teile) / 4.0
    return float(_loesen(A, P, R)[start_index(A)])


def rueckstand(v, v_opt, v_zufall):
    """0 = optimal, 1 = so gut wie zufällige Befehle."""
    return (v_opt - v) / (v_opt - v_zufall)
