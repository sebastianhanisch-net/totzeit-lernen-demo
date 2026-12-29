"""SARSA(λ) mit ersetzenden Spuren und die Umgänge mit der Totzeit, viele Läufe gleichzeitig.

ignorieren    Werte je (Zelle, befohlene Richtung), als wirkte der Befehl sofort.
vorausrechnen Werte je (Zelle, wirkender Befehl); gewählt wird in der Zelle, in der der Befehl nach gelerntem Modell wirkt.
merken        Werte je (Zelle, alle Befehle unterwegs, Befehl).
gutschreiben  Werte wie bei vorausrechnen, gewählt wird in der jetzigen Zelle (nur im Fachteil).

Jeder Lauf hat seinen eigenen Zufallsstrom und seinen eigenen Spurenzeiger: Lauf i hängt nicht davon ab, wie viele Läufe gleichzeitig rechnen.
"""

import numpy as np

import rw_logdaten as ld
import rw_rng as rng
import tzl_constants as C
from rw_welt import rutsch_richtung
from tzl_welt import KEIN, naechster_befehl, schlange_weiter

VERFAHREN = ("ignorieren", "vorausrechnen", "merken", "gutschreiben")
TOL = 1e-9
BLOCK = 2000                # so viele Schritte Zufallszahlen werden auf einmal gezogen (spart Speicher, ändert nichts)


class Spur:
    """Die zuletzt besuchten (Zeile, Richtung)-Paare je Lauf mit abklingendem Gewicht (ersetzende Spur, Ringspeicher)."""

    def __init__(self, laeufe, gamma, lam, alpha):
        self.abkling, self.alpha = gamma * lam, alpha
        self.laenge = int(np.ceil(np.log(0.001) / np.log(self.abkling))) if lam > 0 else 1   # ältere Gewichte liegen unter 0,001
        self.x = np.zeros((laeufe, self.laenge), dtype=np.int64)
        self.a = np.zeros((laeufe, self.laenge), dtype=np.int64)
        self.gewicht = np.zeros((laeufe, self.laenge))
        self.zeiger = np.zeros(laeufe, dtype=np.int64)
        self.ar = np.arange(laeufe)

    def anwenden(self, Q, maske, x, a, ziel):
        """Für die Läufe in `maske`: Fehler ziel − Q[x, a] bilden, (x, a) mit Gewicht 1 eintragen, alle Paare der Spur anpassen."""
        if not maske.any():
            return
        delta = np.where(maske, ziel - Q[self.ar, x, a], 0.0)
        self.gewicht[maske[:, None] & (self.x == x[:, None]) & (self.a == a[:, None])] = 0.0
        self.gewicht[maske, :] *= self.abkling
        i = self.ar[maske]
        self.x[i, self.zeiger[i]] = x[i]
        self.a[i, self.zeiger[i]] = a[i]
        self.gewicht[i, self.zeiger[i]] = 1.0
        self.zeiger[i] = (self.zeiger[i] + 1) % self.laenge
        np.add.at(Q, (self.ar[:, None], self.x, self.a), self.alpha * delta[:, None] * self.gewicht)

    def leeren(self, maske):
        self.gewicht[maske] = 0.0


class Modell:
    """Gelerntes Modell je Lauf: zu jeder (Zelle, Befehl) die bisher am häufigsten gesehene Folgezelle, anfangs die Zelle selbst."""

    def __init__(self, laeufe, zellen):
        self.zaehler = np.zeros((laeufe, zellen, 4, zellen), dtype=np.int32)
        self.folge = np.tile(np.arange(zellen)[None, :, None], (laeufe, 1, 4))
        self.ar = np.arange(laeufe)

    def beobachten(self, wirkt, s, befehl, s2):
        ar, j = self.ar, np.minimum(befehl, 3)
        self.zaehler[ar, s, j, s2] += wirkt
        besser = wirkt & (self.zaehler[ar, s, j, s2] > self.zaehler[ar, s, j, self.folge[ar, s, j]])
        self.folge[ar, s, j] = np.where(besser, s2, self.folge[ar, s, j])

    def vorausschau(self, A, s, schlange):
        """Wie `Aufgabe.vorausschau`, je Lauf mit dem eigenen Modell."""
        z = s.copy()
        rest = schlange.copy()
        for _ in range(A.d):
            befehl = rest % 5
            rest = rest // 5
            geht = (befehl != KEIN) & ~A.ende[z]
            z = np.where(geht, self.folge[self.ar, z, np.minimum(befehl, 3)], z)
        return z


def wuerfe(seed, laeufe, von, bis, erster_lauf=0):
    """Zufallszahlen der Schritte von..bis-1: (Erkunden, Zufallsrichtung, Rutschen, Gleichstand).

    Zählerbasiert: der Wurf hängt nur von (Seed, Zweck, Lauf, Schritt) ab, nicht davon, in welchen Blöcken gezogen wird."""
    lauf = np.arange(erster_lauf, erster_lauf + laeufe, dtype=np.uint64)[:, None]
    zz = np.arange(von, bis, dtype=np.uint64)[None, :]
    return (rng.uniform(seed, rng.STROM_ERKUNDEN, lauf, zz),
            rng.ganzzahl(seed, rng.STROM_ZUFALLSAKTION, lauf, zz, 4).astype(np.int8),
            rng.uniform(seed, rng.STROM_RUTSCHEN, lauf, zz),
            rng.uniform(seed, rng.STROM_TIEBREAK, lauf[..., None], zz[..., None] * np.uint64(4) + np.arange(4, dtype=np.uint64)))


def waehle(q, u_gleich, u_erkunden, zufallsrichtung, eps):
    """ε-gierig je Lauf; unter gleich guten Richtungen (Abstand höchstens 1e-9) entscheidet der Wurf."""
    gier = np.where(q >= q.max(axis=1, keepdims=True) - TOL, u_gleich, -1.0).argmax(axis=1)
    return np.where(u_erkunden < eps, zufallsrichtung, gier)


def lernen(A, verfahren, laeufe, punkte, q0=None, alpha=None, eps=None, lam=None, seed=None, erster_lauf=0):
    """Liefert je Messpunkt die gierigen Politiken aller Läufe: {Schritt: [(S, B)-Politik, ...]}.

    q0 Startwert aller Werte, alpha Schrittweite, eps Anteil zufälliger Befehle, lam Spurlänge; ohne Angabe die Werte aus tzl_constants."""
    q0 = C.Q0 if q0 is None else q0
    alpha = C.ALPHA if alpha is None else alpha
    eps = C.EPS if eps is None else eps
    lam = C.LAMBDA if lam is None else lam
    seed = C.SEED_LERNEN if seed is None else seed
    w, S, B, d, R = A.welt, A.S, A.B, A.d, laeufe
    schritte = max(punkte)
    merken, voraus = verfahren == "merken", verfahren == "vorausrechnen"
    if verfahren not in VERFAHREN:
        raise ValueError(verfahren)
    prio = ld.prioritaet(A.inst, 7 * w.seed + 1)
    Q = np.full((R, S * B if merken else S, 4), float(q0))
    spur = Spur(R, A.gamma, lam, alpha)
    modell = Modell(R, S) if voraus else None
    ar = np.arange(R)
    s = np.full(R, w.start)
    b = np.full(R, A.leer)
    t_ep = np.zeros(R, dtype=np.int64)
    px, pa, pr = np.zeros(R, dtype=np.int64), np.zeros(R, dtype=np.int64), np.zeros(R)     # das noch nicht verbuchte Paar und seine Belohnung
    offen = np.zeros(R, dtype=bool)
    ergebnis, punktmenge = {}, set(punkte)

    def politik(i):
        if merken:
            return ld.politik_aus_q(Q[i], np.repeat(prio, B, axis=0)).reshape(S, B)
        g = ld.politik_aus_q(Q[i], prio)
        if voraus:
            return g[A.vorausschau(A.s, A.b, modell.folge[i])].reshape(S, B)
        return np.repeat(g[:, None], B, axis=1)

    for t in range(schritte):
        i_block = t % BLOCK
        if i_block == 0:
            u_eps, a_rnd, u_rut, u_tie = wuerfe(seed, R, t, min(t + BLOCK, schritte), erster_lauf)
        sicht = modell.vorausschau(A, s, b) if voraus else s * B + b if merken else s
        a = waehle(Q[ar, sicht], u_tie[:, i_block], u_eps[:, i_block], a_rnd[:, i_block], eps)
        e = naechster_befehl(b) if d else a
        wirkt = e != KEIN
        richtung = rutsch_richtung(np.where(wirkt, e, 0), u_rut[:, i_block], w.p, w.rutschen)
        s2 = np.where(wirkt, w.bewegung[s, richtung], s)
        r = np.where(wirkt, A.inst.Rtab[s, richtung], A.inst.bel.schritt)
        if merken:
            x, k, gilt = s * B + b, a, np.ones(R, dtype=bool)
        elif verfahren == "ignorieren":
            x, k, gilt = s, a, np.ones(R, dtype=bool)
        else:
            x, k, gilt = s, np.where(wirkt, e, 0), wirkt
        spur.anwenden(Q, offen & gilt, px, pa, pr + A.gamma * Q[ar, x, k])
        px, pa, pr, offen = np.where(gilt, x, px), np.where(gilt, k, pa), np.where(gilt, r, pr), offen | gilt
        if voraus:
            modell.beobachten(wirkt, s, e, s2)
        b2 = schlange_weiter(b, a, d) if d else b
        am_ziel = A.ende[s2]
        t_ep += 1
        fertig = am_ziel | (t_ep >= C.EPISODE)
        spur.anwenden(Q, offen & am_ziel, px, pa, pr.copy())                       # am Ziel zählt keine Zukunft
        abbruch = fertig & ~am_ziel & offen                                        # nach 64 Schritten: mit dem besten Folgewert abschließen
        x2 = s2 * B + b2 if merken else s2
        spur.anwenden(Q, abbruch, px, pa, pr + A.gamma * Q[ar, x2].max(axis=1))
        spur.leeren(fertig)
        offen &= ~fertig
        s = np.where(fertig, w.start, s2)
        b = np.where(fertig, A.leer, b2)
        t_ep = np.where(fertig, 0, t_ep)
        if t + 1 in punktmenge:
            ergebnis[t + 1] = [politik(i) for i in range(R)]
    return ergebnis
