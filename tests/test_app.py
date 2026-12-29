"""Rauchtests mit Streamlits AppTest: Start, jeder Knopf, jede Totzeit, Permalink."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import tzl_constants as C
import tzl_presets as P

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(params=None) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_start_zeigt_drei_kennzahlen_ein_bild_und_ein_urteil():
    at = _app()
    assert [m.label for m in at.metric] == list(C.UMGANG_NAME)
    assert len(at.get("plotly_chart")) == 1
    assert len(at.success) + len(at.info) + len(at.warning) >= 1


def test_jeder_knopf():
    labels = [b.label for b in _app().button]
    assert len(labels) == len(C.PRESETS) + 1
    for index, label in enumerate(labels):
        at = _app()
        at.button[index].click().run()
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_neues_labyrinth_wechselt_das_labyrinth():
    at = _app()
    vorher = at.selectbox(key="lab_select").value
    next(b for b in at.button if "Neues Labyrinth" in b.label).click().run()
    assert at.selectbox(key="lab_select").value != vorher


@pytest.mark.parametrize("d", C.TOTZEITEN)
def test_jede_totzeit(d):
    at = _app()
    at.radio(key="d_radio").set_value(d).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert len(at.metric) == (1 if d == 0 else 3)


@pytest.mark.parametrize("lab", [C.LABYRINTHE[0], C.LABYRINTHE[-1]])
def test_erstes_und_letztes_labyrinth(lab):
    at = _app()
    at.selectbox(key="lab_select").set_value(lab).run()
    assert not at.exception


def test_permalink_uebernimmt_gueltige_werte():
    at = _app({"totzeit": "3", "lab": "507"})
    assert (at.radio(key="d_radio").value, at.selectbox(key="lab_select").value) == (3, 507)


def test_permalink_uebergeht_unbekannte_werte():
    at = _app({"totzeit": "7", "lab": "abc"})
    assert at.radio(key="d_radio").value == P.SETTING_SPECS["d_radio"].default
    assert at.selectbox(key="lab_select").value == P.SETTING_SPECS["lab_select"].default
