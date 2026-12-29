"""Jede Zahl der README gegen daten/tzl_daten.npz: Tabellen Zeile für Zeile, dazu die Sätze mit Zahlen."""

from pathlib import Path

import pytest

import tzl_constants as C
import tzl_evaluation as E

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
z = E.zahl
UMGAENGE = ("ignorieren", "vorausrechnen", "merken")
VARIANTEN = (("startwert_0", "Startwert 0 statt −10"), ("klein", "Schrittweite und Zufallsanteil 0,02"), ("spur_95", "längere Spur (λ = 0,95)"))


def _abschnitt(titel):
    return README.split(titel, 1)[1].split("\n###", 1)[0].split("\n## ", 1)[0]


def _ab(x):
    return "nicht" if x is None else E.tausend(x)


@pytest.mark.parametrize("d", C.TOTZEITEN)
def test_tabelle_rueckstand(d):
    for k, (ab, frueh, ende, ankunft, schlecht) in enumerate(E.tabelle(d)):
        name = "alle drei (dasselbe Verfahren)" if d == 0 else C.UMGANG_NAME[k]
        zeile = f"| {d} | {name} | {_ab(ab)} | {z(frueh)} | {z(ende)} | {E.von_100(ankunft)} | {E.von_100(schlecht)} |"
        assert zeile in _abschnitt("### Rückstand nach 20.000"), zeile


@pytest.mark.parametrize("d", [1, 2, 3])
@pytest.mark.parametrize("schritt", [C.FRUEH, C.SCHRITTE])
def test_zaehlungen(d, schritt):
    x = E.zaehlungen(d, schritt)
    zeile = (f"| {d} | {E.tausend(schritt)} | {x['voraus_vor_ignorieren']} | {x['voraus_vor_merken']} | {x['merken_vor_ignorieren']} "
             f"| {x['merken_vor_voraus']} |")
    assert zeile in _abschnitt("### Zählungen je Labyrinth")
    assert x["merken_vor_voraus"] == 0                    # „endet in keinem Labyrinth … vor Vorausrechnen“


def test_bester_wert():
    a, b, c, d = (z(E.bester_wert(k)) for k in C.TOTZEITEN)
    assert f"{a} ohne Totzeit, {b}, {c} und {d} bei d = 1, 2, 3" in README


def test_lange_laeufe():
    teil = _abschnitt("### Befehle merken bei Totzeit 3")
    werte = E.lange_laeufe()
    assert "| " + " | ".join(E.tausend(p) for p, _, _ in werte) + " |" in teil
    assert "| Rückstand, Mittel | " + " | ".join(z(m) for _, m, _ in werte) + " |" in teil
    assert "| größtes Labyrinth | " + " | ".join(z(g) for _, _, g in werte) + " |" in teil


@pytest.mark.parametrize("name, text", VARIANTEN)
def test_tabelle_varianten(name, text):
    for d in (1, 2, 3):
        for schritt in (C.FRUEH, C.SCHRITTE):
            zeile = f"| {text}, nach {E.tausend(schritt)} | {d} | " + " | ".join(z(E.variante(name, d, u, schritt)[0]) for u in UMGAENGE) + " |"
            assert zeile in _abschnitt("### Andere Einstellungen"), zeile


def test_saetze_zum_startwert():
    s = lambda d, t: E.variante("startwert_0", d, "merken", t)[0]
    ohne = lambda d, t: E.tabelle(d)[E.MERKEN][1 if t == C.FRUEH else 2]
    assert f"{z(s(2, C.FRUEH))} statt {z(ohne(2, C.FRUEH))} bei Totzeit 2" in README
    assert f"({z(s(3, C.SCHRITTE))} statt {z(ohne(3, C.SCHRITTE))})" in README
    for d in (1, 2):
        assert s(d, C.SCHRITTE) <= ohne(d, C.SCHRITTE) + C.EGAL


def test_saetze_zu_den_kleinen_lernwerten():
    a, b, c = (z(E.variante("klein", d, "ignorieren", C.FRUEH)[0]) for d in (1, 2, 3))
    assert f"nach 20.000 Schritten bei {a}, {b} und {c}" in README
    klein = [int(round(100 * E.variante("klein", d, "ignorieren", C.SCHRITTE)[1])) for d in (1, 2, 3)]
    sonst = [int(round(100 * E.tabelle(d)[E.IGNORIEREN][3])) for d in (1, 2, 3)]
    assert "({}, {} und {} statt {}, {} und {} von 100 Fahrten)".format(*klein, *sonst) in README


def test_gutschreiben():
    for d in (1, 2, 3):
        zeile = f"| {d} | " + " | ".join(z(E.variante("gutschreiben", d, "gutschreiben", t)[0]) for t in (C.FRUEH, C.SCHRITTE)) + " |"
        assert zeile in _abschnitt("### Nur richtig gutschreiben"), zeile


@pytest.mark.parametrize("p", [0.0, 0.1, 0.3])
def test_volles_wissen(p):
    for d in (1, 2, 3):
        zeile = f"| {z(p, 1)} | {d} | " + " | ".join(z(E.volles_wissen(d, p, k)[0], 3) for k in ("ignorieren", "warten", "vorausrechnen")) + " |"
        assert zeile in _abschnitt("### Mit vollem Wissen"), zeile


def test_nur_gutschreiben_liegt_hinter_dem_ignorieren():
    for d in (1, 2, 3):
        for spalte, t in ((1, C.FRUEH), (2, C.SCHRITTE)):
            assert E.variante("gutschreiben", d, "gutschreiben", t)[0] > E.tabelle(d)[E.IGNORIEREN][spalte], (d, t)


def test_gelerntes_ignorieren_gegen_den_fertigen_plan():
    gelernt = [E.tabelle(d)[E.IGNORIEREN][2] for d in (1, 2, 3)]
    plan = [E.volles_wissen(d, 0.1, "ignorieren")[0] for d in (1, 2, 3)]
    assert all(g < p for g, p in zip(gelernt, plan))
    assert f"({', '.join(z(g) for g in gelernt)}) als das" in README
    assert f"Plan ({', '.join(z(p) for p in plan)})." in README
    mittel = [float(E.lade()["mittel"][:, d, E.IGNORIEREN, -1].mean()) for d in (1, 2, 3)]
    assert f"Im Mittel über alle Läufe ({', '.join(z(m) for m in mittel)})" in README
    assert all(abs(m - p) < C.EGAL for m, p in zip(mittel, plan))


def test_die_zehn_labyrinthe_der_langen_laeufe_sind_schwerer():
    median = E.lade()["median"][:, 3, E.MERKEN, -1]
    assert f"Median je Labyrinth bei {z(median[:10].mean())} statt {z(median.mean())}" in README


def test_merken_ist_bei_totzeit_drei_im_mittel_noch_nicht_fertig():
    assert E.mittel_ueber_labyrinthe(3)[E.MERKEN][-1] > C.SCHWELLE


def test_ohne_rutschen_ist_vorausrechnen_exakt_optimal():
    for d in (1, 2, 3):
        assert abs(E.volles_wissen(d, 0.0, "vorausrechnen")[0]) < 1e-6      # gespeichert als float32


def test_ignorieren_kommt_bei_totzeit_zwei_und_drei_nie_unter_die_schwelle():
    for d in (2, 3):
        assert E.mittel_ueber_labyrinthe(d)[E.IGNORIEREN].min() > C.SCHWELLE
