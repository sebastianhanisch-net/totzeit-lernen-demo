"""Der Urteilssatz über alle 30 Labyrinthe und 4 Totzeiten: die Wortwahl passt zu den Zahlen des gezeigten Falls."""

import pytest

import tzl_constants as C
import tzl_evaluation as E


@pytest.mark.parametrize("d", C.TOTZEITEN)
@pytest.mark.parametrize("lab", C.LABYRINTHE)
def test_urteil_passt_zu_den_zahlen(lab, d):
    f = E.fall(E.Settings(d, lab))
    art, satz = E.urteil(f)
    i, v, m = f.frueh
    if d == 0:
        assert art == "info" and "dasselbe Verfahren" in satz
        assert f.frueh[0] == f.frueh[1] == f.frueh[2] and f.ende[0] == f.ende[1] == f.ende[2]
        return
    vorn = v <= min(i, m) + C.EGAL
    assert (art, "vorn oder gleichauf" in satz, "nicht vorn" in satz) == (("success", True, False) if vorn else ("warning", False, True))
    ie, ve, me = f.ende
    assert ("aufgeholt" in satz) == (me <= ve + C.EGAL)
    assert ("noch bei" in satz) == (me > ve + C.EGAL)
    assert ("besser als Vorausrechnen" in satz) == (me < ve - C.EGAL)
    assert f"in {E.von_100(f.ankunft[0])} Fahrten" in satz and f"mit Vorausrechnen in {E.von_100(f.ankunft[1])}" in satz


def test_alle_rueckstaende_sind_nicht_negativ():
    daten = E.lade()
    for k in ("median", "mittel"):
        assert daten[k].min() >= -1e-6, k
    assert daten["var_median"].min() >= -1e-6 and daten["voll"][..., 0].min() >= -1e-6 and daten["lang"].min() >= -1e-6


def test_zahl_schreibt_komma_und_kein_minus_null():
    assert (E.zahl(0.5), E.zahl(-0.001), E.zahl(-6.0, 1), E.tausend(100000), E.von_100(0.996)) == ("0,50", "0,00", "−6,0", "100.000", "100 von 100")
