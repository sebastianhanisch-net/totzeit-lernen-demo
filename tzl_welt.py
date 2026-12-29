"""Das Lager mit Totzeit: ein Befehl wirkt erst d Schritte, nachdem er gegeben wurde.

Die Welt (8 x 8, Regale, Rutschen quer, Belohnung) kommt aus den gemeinsamen Dateien rw_*. Neu ist nur die Befehlsschlange: die d Befehle, die unterwegs sind,
als Zahl zur Basis 5 (0 bis 3 = Richtung, 4 = keiner), niedrigste Stelle = wirkt als Nächstes. Am Start jeder Fahrt ist nichts unterwegs.
"""

import numpy as np

import rw_logdaten as ld

KEIN = 4                    # Platz in der Schlange ohne Befehl: der Roboter steht


def schlange_leer(d):
    return sum(KEIN * 5 ** i for i in range(d))


def naechster_befehl(schlange):
    """Der Befehl, der in diesem Schritt wirkt."""
    return schlange % 5


def schlange_weiter(schlange, befehl, d):
    """Der vorderste Befehl fällt heraus, der eben gegebene wird hinten angestellt."""
    return schlange // 5 + befehl * 5 ** (d - 1)


def befehle(schlange, d):
    """Die Befehle unterwegs in der Reihenfolge, in der sie wirken."""
    return [(schlange // 5 ** i) % 5 for i in range(d)]


class Aufgabe:
    """Labyrinth mit Zufalls-Seed `lab`, Totzeit `d`, Rutschwahrscheinlichkeit `p`; `welt` übergibt stattdessen eine fertige Welt (Handbeispiele)."""

    def __init__(self, lab, d, p, welt=None):
        self.inst = ld.Inst(8, lab, p) if welt is None else ld.Inst(welt=welt)
        p = self.inst.p
        w = self.welt = self.inst.welt
        self.d, self.p, self.S = d, p, w.n
        self.B = 5 ** d
        self.leer = schlange_leer(d)
        self.gamma = self.inst.gamma
        self.ende = w.endzustand
        self.s = np.repeat(np.arange(self.S), self.B)               # alle Zustände (Zelle, Schlange) als zwei Spalten
        self.b = np.tile(np.arange(self.B), self.S)

    def vorausschau(self, zelle, schlange, folge):
        """Zelle, in der der nächste neue Befehl voraussichtlich wirkt: die Befehle unterwegs der Reihe nach auf `zelle` angewandt.

        folge[..., s, a] ist die erwartete Folgezelle. `zelle` und `schlange` sind gleich geformte Arrays."""
        z = np.array(zelle)
        for befehl in befehle(np.asarray(schlange), self.d):
            geht = (befehl != KEIN) & ~self.ende[z]
            z = np.where(geht, folge[z, np.minimum(befehl, 3)], z)
        return z
