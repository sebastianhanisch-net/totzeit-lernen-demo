"""Gemeinsame Fixtures: Projektordner auf den Pfad und die Mini-Instanz, ein Gang aus vier Feldern (Start links, Ziel rechts)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import rw_welt  # noqa: E402
from tzl_welt import Aufgabe  # noqa: E402


@pytest.fixture
def gang():
    """gang(d, p=0): Aufgabe auf dem Gang 0 - 1 - 2 - 3 (Ziel) mit Totzeit d."""
    def bauen(d, p=0.0):
        return Aufgabe(0, d, p, welt=rw_welt.baue_welt(np.zeros((1, 4), dtype=bool), p=p))
    return bauen
