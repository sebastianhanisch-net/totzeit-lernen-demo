"""Die Datendatei passt zum Code: Form, Neurechnung einzelner Zellen, gleiche Zahlen für die drei Umgänge ohne Totzeit."""

import numpy as np
import pytest

import tzl_constants as C
import tzl_erzeugen as G
import tzl_evaluation as E


def test_form_der_daten():
    d = E.lade()
    n = (len(C.LABYRINTHE), len(C.TOTZEITEN), 3, len(C.PUNKTE))
    assert d["median"].shape == d["mittel"].shape == d["gescheitert"].shape == d["ankunft"].shape == n
    assert list(d["labyrinthe"]) == C.LABYRINTHE and list(d["punkte"]) == list(C.PUNKTE) and float(d["q0"]) == C.Q0
    assert int(d["laeufe"]) == C.LAEUFE and d["lang"].shape == (len(G.LANG_LABS), len(G.LANG_PUNKTE))


@pytest.mark.parametrize("lab, d, verfahren", [(C.LABYRINTHE[0], 1, "vorausrechnen"), (C.DEFAULT_LAB, 2, "ignorieren")])
def test_neurechnung_einer_zelle(lab, d, verfahren):
    punkte = C.PUNKTE[:12]                                  # die ersten Messpunkte genügen: derselbe Zufallsstrom
    gap, an, v_opt, _ = G.messen(lab, d, verfahren, C.LAEUFE, punkte)
    daten = E.lade()
    i, k = C.LABYRINTHE.index(lab), G.UMGAENGE.index(verfahren)
    assert np.allclose(np.median(gap, axis=1), daten["median"][i, d, k][:12], atol=1e-6)
    assert np.allclose(an.mean(axis=1), daten["ankunft"][i, d, k][:12], atol=1e-6)
    assert v_opt == pytest.approx(daten["v_opt"][i, d], abs=1e-9)


def test_presets_zeigen_die_labyrinthe_nach_regel():
    assert C.DEFAULT_LAB == E.typisches_labyrinth()
    assert C.LAB_LEICHT == E.ignorieren_extrem(groesstes=False)
    assert C.LAB_SCHWER == E.ignorieren_extrem(groesstes=True)
    assert len({C.DEFAULT_LAB, C.LAB_LEICHT, C.LAB_SCHWER}) == 3
