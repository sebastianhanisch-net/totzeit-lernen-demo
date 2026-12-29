"""Konstanten: Messaufbau, Auswahlwerte, Namen, Farben, Presets."""

# Lager und Lernverfahren
P_RUTSCHEN = 0.1
LAMBDA, ALPHA, EPS, EPISODE = 0.8, 0.1, 0.1, 64
Q0 = -10.0                          # Startwert aller Werte, etwa so viel wie eine gute Fahrt wert ist (0 bremst „merken“ stark)
SEED_LERNEN = 991

# Messung (alle Kurven sind vorgerechnet: tzl_erzeugen.py)
LABYRINTHE = list(range(500, 530))
TOTZEITEN = (0, 1, 2, 3)
LAEUFE = 40
PUNKTE = tuple(range(1000, 10001, 1000)) + tuple(range(15000, 100001, 5000))
SCHRITTE = PUNKTE[-1]
FRUEH = 20000                       # der frühe Stand, den App und Text neben dem Ende nennen
SCHWELLE = 0.05                     # „nahezu optimal“: Rückstand darunter
EGAL = 0.02                         # Rückstände, die höchstens so weit auseinanderliegen, gelten als gleich gut

# Anzeige. Reihenfolge der Umgänge wie in den Daten: ignorieren, vorausrechnen, merken
UMGANG_NAME = ("Totzeit ignorieren", "Vorausrechnen", "Befehle merken")
UMGANG_FARBE = ("#d97706", "#2F6B65", "#7c3aed")
UMGANG_STRICH = ("solid", "solid", "solid")

# Voreinstellung und Presets: die Labyrinthe sind nach Regeln bestimmt (tzl_evaluation.typisches_labyrinth, ignorieren_extrem), mit Test
DEFAULT_D = 2
DEFAULT_LAB, LAB_LEICHT, LAB_SCHWER = 513, 516, 509

PRESETS = {
    "Typisches Lager (Voreinstellung)": {"d": DEFAULT_D, "lab": DEFAULT_LAB},
    "Ignorieren klappt fast": {"d": DEFAULT_D, "lab": LAB_LEICHT},
    "Ignorieren scheitert eher": {"d": DEFAULT_D, "lab": LAB_SCHWER},
}
PRESET_HELP = {
    "Typisches Lager (Voreinstellung)": "Zwei Schritte Totzeit in dem Labyrinth, das unter den 30 am nächsten am mittleren Fall (Median) liegt.",
    "Ignorieren klappt fast": "Zwei Schritte Totzeit in dem Labyrinth, in dem Ignorieren von den 30 am besten abschneidet.",
    "Ignorieren scheitert eher": "Zwei Schritte Totzeit in dem Labyrinth, in dem Ignorieren von den 30 am schlechtesten abschneidet.",
}
