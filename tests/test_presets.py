"""Presets: vollständig, gültige Werte, erstes Preset = Standardeinstellung."""

import tzl_constants as C
import tzl_evaluation as E
import tzl_presets as P


def test_jedes_preset_hat_hilfetext_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_sind_auswaehlbar():
    for preset in C.PRESETS.values():
        for key, value in preset.items():
            assert value in P.SETTING_SPECS[P.PRESET_KEYS[key]].options


def test_erstes_preset_ist_die_voreinstellung():
    assert E.Settings(**next(iter(C.PRESETS.values()))) == E.Settings()


def test_setting_specs_decken_jeden_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
