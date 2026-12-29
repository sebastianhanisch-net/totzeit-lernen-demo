# Der Befehl kommt zu spät – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-totzeit-lernen-demo.streamlit.app/)** · [GitHub](https://github.com/sebastianhanisch-net/totzeit-lernen-demo)

Ein Lagerroboter lernt durch Ausprobieren, zur Packstation zu fahren. Seine Befehle wirken erst **1 bis 3 Schritte später**: Während er den nächsten wählt,
sind noch ältere unterwegs. Die Demo vergleicht drei Umgänge damit:

* **Totzeit ignorieren:** eine Tabellenzeile je Feld, gewählt wird für das Feld, auf dem er gerade steht.
* **Vorausrechnen:** Er bestimmt mit einem selbst gelernten Modell, wo er stehen wird, wenn der neue Befehl wirkt, und wählt für dieses Feld.
* **Befehle merken:** eine Zeile je Feld **und** Folge von Befehlen unterwegs.

Verwandt: [Wie weit zurück?](https://github.com/sebastianhanisch-net/gedaechtnis-fenster-demo),
[Die Leitung mitrechnen](https://github.com/sebastian-hanisch/leitung-mitrechnen-demo), [SARSA(λ)](https://github.com/sebastianhanisch-net/sarsa-lambda-demo).

## Merksatz

> **Für dieses Lager:** Ist die Totzeit fest und bekannt, lernt der Roboter am schnellsten, wenn er vorausrechnet. Alle Befehle unterwegs zu merken geht auch,
> braucht aber mit jedem Schritt Totzeit viel mehr Erfahrung. Wer beim Lernen die Totzeit ignoriert, liegt auch nach 100.000 Schritten im Mittel zurück, umso mehr, je länger sie ist.

## Modell

* Lager 8 × 8, Regale mit Wahrscheinlichkeit 22 %, Rutschen 0,1, Schritt −1, Zielschritt netto +9, γ = 0,99, höchstens 64 Schritte je Fahrt.
* Ein Befehl wirkt nach d Schritten; am Start jeder Fahrt ist nichts unterwegs (der Roboter wartet), am Ziel verfallen offene Befehle.
* **Lernen:** SARSA(λ = 0,8), ersetzende Spuren, Schrittweite 0,1, 10 % zufällige Befehle, Startwert −10.
* **Kennzahl Rückstand:** Abstand zum besten Fahren **bei dieser Totzeit**, geteilt durch den Abstand zwischen diesem und zufälligen Befehlen, exakt berechnet
  (0 = bestmöglich, 1 = wie zufällig, über 1 schlechter).
* Auch das Beste ist mit Totzeit schlechter: Wert am Start im Mittel −6,00 ohne Totzeit, −7,38, −8,76 und −10,06 bei d = 1, 2, 3.

## Befunde

Alle Zahlen: Labyrinthe 500 bis 529, je 40 Läufe (Zufallsquelle SplitMix64). **Rückstände:** je Labyrinth der Median über die Läufe, darüber das Mittel;
**Ankunft und gescheiterte Läufe:** Anteil über alle Läufe.
Die Tests rechnen die Tabellen aus `daten/tzl_daten.npz` nach.

### Rückstand nach 20.000 und 100.000 Lernschritten

| Totzeit | Umgang | unter 0,05 ab | nach 20.000 | nach 100.000 | Fahrten, die ankommen | gescheiterte Läufe |
|---|---|---|---|---|---|---|
| 0 | alle drei (dasselbe Verfahren) | 4.000 | 0,01 | 0,00 | 100 von 100 | 1 von 100 |
| 1 | Totzeit ignorieren | 15.000 | 0,04 | 0,03 | 97 von 100 | 10 von 100 |
| 1 | Vorausrechnen | 4.000 | 0,01 | 0,00 | 99 von 100 | 2 von 100 |
| 1 | Befehle merken | 20.000 | 0,02 | 0,01 | 100 von 100 | 0 von 100 |
| 2 | Totzeit ignorieren | nicht | 0,08 | 0,08 | 91 von 100 | 37 von 100 |
| 2 | Vorausrechnen | 5.000 | 0,01 | 0,01 | 99 von 100 | 3 von 100 |
| 2 | Befehle merken | 55.000 | 0,58 | 0,02 | 100 von 100 | 0 von 100 |
| 3 | Totzeit ignorieren | nicht | 0,17 | 0,13 | 82 von 100 | 66 von 100 |
| 3 | Vorausrechnen | 7.000 | 0,01 | 0,01 | 99 von 100 | 3 von 100 |
| 3 | Befehle merken | nicht | 1,01 | 0,15 | 84 von 100 | 30 von 100 |

„Unter 0,05 ab“: erster Messpunkt, ab dem das Mittel bis 100.000 Schritte darunter bleibt. „Ankommen“ und „gescheitert“ (Rückstand eines Laufs über 0,1) nach
100.000 Schritten; angekommen heißt: in höchstens 64 Schritten am Ziel.

### Zählungen je Labyrinth (von 30)

Gezählt wird, wo der erste Umgang um **mehr als 0,02** besser ist als der zweite.

| Totzeit | Schritte | Vorausrechnen vor Ignorieren | Vorausrechnen vor Merken | Merken vor Ignorieren | Merken vor Vorausrechnen |
|---|---|---|---|---|---|
| 1 | 20.000 | 25 | 9 | 13 | 0 |
| 2 | 20.000 | 29 | 30 | 1 | 0 |
| 3 | 20.000 | 30 | 30 | 0 | 0 |
| 1 | 100.000 | 19 | 0 | 16 | 0 |
| 2 | 100.000 | 28 | 2 | 27 | 0 |
| 3 | 100.000 | 29 | 21 | 21 | 0 |

Merken holt also auf, endet aber in keinem Labyrinth und bei keiner Totzeit um mehr als 0,02 vor Vorausrechnen.

### Befehle merken bei Totzeit 3, längere Läufe

Labyrinthe 500 bis 509, je 5 Läufe; hier das **Mittel** über die Läufe (oben der Median). Bei 100.000 Schritten steht hier ein höherer Wert als oben, vor allem weil
diese zehn Labyrinthe fürs Merken schwerer sind (auch oben liegen sie im Median je Labyrinth bei 0,25 statt 0,15); dazu kommt das Mittel statt des Medians.

| Lernschritte | 100.000 | 200.000 | 400.000 | 700.000 | 1.000.000 |
|---|---|---|---|---|---|
| Rückstand, Mittel | 0,27 | 0,06 | 0,02 | 0,02 | 0,01 |
| größtes Labyrinth | 0,99 | 0,37 | 0,03 | 0,02 | 0,02 |

### Andere Einstellungen

Je 10 Läufe, sonst wie oben. Rückstand:

| Einstellung | Totzeit | ignorieren | vorausrechnen | merken |
|---|---|---|---|---|
| Startwert 0 statt −10, nach 20.000 | 1 | 0,04 | 0,00 | 0,04 |
| Startwert 0 statt −10, nach 100.000 | 1 | 0,03 | 0,00 | 0,01 |
| Startwert 0 statt −10, nach 20.000 | 2 | 0,08 | 0,01 | 0,89 |
| Startwert 0 statt −10, nach 100.000 | 2 | 0,09 | 0,01 | 0,01 |
| Startwert 0 statt −10, nach 20.000 | 3 | 0,23 | 0,01 | 1,03 |
| Startwert 0 statt −10, nach 100.000 | 3 | 0,17 | 0,01 | 0,75 |
| Schrittweite und Zufallsanteil 0,02, nach 20.000 | 1 | 0,09 | 0,04 | 0,12 |
| Schrittweite und Zufallsanteil 0,02, nach 100.000 | 1 | 0,05 | 0,01 | 0,03 |
| Schrittweite und Zufallsanteil 0,02, nach 20.000 | 2 | 0,31 | 0,04 | 0,95 |
| Schrittweite und Zufallsanteil 0,02, nach 100.000 | 2 | 0,08 | 0,01 | 0,06 |
| Schrittweite und Zufallsanteil 0,02, nach 20.000 | 3 | 0,71 | 0,05 | 1,02 |
| Schrittweite und Zufallsanteil 0,02, nach 100.000 | 3 | 0,11 | 0,01 | 0,78 |
| längere Spur (λ = 0,95), nach 20.000 | 1 | 0,06 | 0,01 | 0,05 |
| längere Spur (λ = 0,95), nach 100.000 | 1 | 0,05 | 0,02 | 0,03 |
| längere Spur (λ = 0,95), nach 20.000 | 2 | 0,10 | 0,01 | 0,26 |
| längere Spur (λ = 0,95), nach 100.000 | 2 | 0,10 | 0,01 | 0,04 |
| längere Spur (λ = 0,95), nach 20.000 | 3 | 0,15 | 0,01 | 0,97 |
| längere Spur (λ = 0,95), nach 100.000 | 3 | 0,17 | 0,02 | 0,10 |

* **Startwert 0 statt −10** bremst das Merken früh (nach 20.000 Schritten 0,89 statt 0,58 bei Totzeit 2) und bei Totzeit 3 bis zum Ende (0,75 statt 0,15).
  Bei Totzeit 1 und 2 ist er nach 100.000 Schritten nicht schlechter.
* **Schrittweite und Zufallsanteil 0,02** lernen langsamer: Ignorieren liegt nach 20.000 Schritten bei 0,09, 0,31 und 0,71. Nach 100.000 Schritten kommt es
  dafür öfter an (99, 98 und 96 statt 97, 91 und 82 von 100 Fahrten). Wie schlecht Ignorieren ist, hängt also an den Lernwerten.

### Nur richtig gutschreiben

Vorausrechnen besteht aus zwei Dingen: den Wert dem Befehl gutschreiben, der wirklich gewirkt hat, und für das vorausberechnete Feld wählen. Nur das erste:

| Totzeit | nach 20.000 | nach 100.000 |
|---|---|---|
| 1 | 0,13 | 0,08 |
| 2 | 0,12 | 0,12 |
| 3 | 0,20 | 0,19 |

Damit liegt es in diesem Lager bei jeder Totzeit und an beiden Ständen **hinter dem Ignorieren** (Tabelle oben). Der Gewinn des Vorausrechnens kommt hier
also nicht allein aus dem richtigen Gutschreiben.

### Mit vollem Wissen, ohne Lernen

Der Roboter kennt Lagerplan und Rutschwahrscheinlichkeit. „Warten“ heißt: erst wieder befehlen, wenn nichts mehr unterwegs ist. Rückstand:

| Rutschen | Totzeit | ignorieren | warten | vorausrechnen |
|---|---|---|---|---|
| 0,0 | 1 | 0,225 | 0,136 | 0,000 |
| 0,0 | 2 | 0,280 | 0,255 | 0,000 |
| 0,0 | 3 | 0,409 | 0,360 | 0,000 |
| 0,1 | 1 | 0,077 | 0,148 | 0,001 |
| 0,1 | 2 | 0,144 | 0,275 | 0,004 |
| 0,1 | 3 | 0,212 | 0,386 | 0,008 |
| 0,3 | 1 | 0,045 | 0,182 | 0,005 |
| 0,3 | 2 | 0,089 | 0,335 | 0,014 |
| 0,3 | 3 | 0,137 | 0,467 | 0,027 |

Ohne Rutschen ist Vorausrechnen exakt optimal. Das **gelernte** Ignorieren liegt bei Rutschen 0,1 nach 100.000 Schritten im Median der Läufe niedriger
(0,03, 0,08, 0,13) als das Ignorieren mit dem fertigen Plan (0,08, 0,14, 0,21). Im Mittel über alle Läufe (0,06, 0,14, 0,23) verschwindet der Vorsprung: Die Unterschiede zum Plan liegen
bei allen drei Totzeiten unter 0,02.

## Ehrliche Grenzen

* Die Totzeit ist **fest und bekannt**. Unbekannte oder schwankende Totzeit ist nicht gemessen.
* Verspätet ist der **Befehl**. Verspätete Beobachtung ist hier nicht gemessen.
* **Ein Lager-Typ** (8 × 8, diese Belohnung). Größere Lager sind nicht gemessen; dort wächst die Tabelle beim Merken weiter.
* **Tabelle statt neuronales Netz.** Ein Netz kann zwischen Befehlsfolgen verallgemeinern; davon zeigt diese Demo nichts.
* Die Startwerte, Schrittweite und Zufallsanteil verschieben die Zahlen deutlich (Tabelle oben).

## Literatur

Neu ist hier nichts, gezeigt wird Bekanntes an einem kleinen Fall.

* Walsh, Nouri, Li und Littman (2007), *Planning and Learning in Environments with Delayed Feedback*: Vorausrechnen mit Modell und der um die offenen Aktionen
  erweiterte Zustand, dort für **verspätete Beobachtung und Belohnung**; ohne Zufall löst Vorausrechnen den Fall exakt. Für verspätete Befehle ist das hier exakt
  nachgerechnet.
* Schuitema, Buşoniu, Babuška und Jonker (2010), *Control Delay in Reinforcement Learning for Real-Time Dynamic Systems*: den Wert dem wirkenden Befehl
  gutschreiben. Dort in einem großen Labyrinth (Totzeit 2, 10⁶ Schritte) mindestens doppelt so gut wie gewöhnliches SARSA(λ) bei gleicher Schrittweite; in diesem
  Lager (andere Kennzahl, 100.000 Schritte) liegt es dahinter.
* Derman, Dalal und Mannor (2021), *Acting in Delayed Environments with Non-Stationary Markov Policies*: Vorausrechnen als Lernverfahren.

## Verifikation

* **Handrechnung** auf einem Gang mit vier Feldern: Befehlsschlange, Vorausschau, exakte Werte, ein Lernschritt der Spur (`tests/test_hand.py`).
* **Zweiter Rechenweg:** Wertiteration und SARSA(λ) Schritt für Schritt ohne Vektorrechnung (`tests/test_oracle_totzeit_lernen.py`).
* **Eigenschaften:** Läufe unabhängig; ohne Totzeit sind die drei Umgänge bitgleich; ohne Rutschen ist Vorausrechnen mit richtigem Plan exakt optimal
  (`tests/test_kern.py`).
* **Daten:** Neurechnung zweier Zellen gegen die Datei, Wahl der Beispiel-Labyrinthe nach Regel (`tests/test_edge_cases.py`).
* **Aussagen:** die Tabellen dieser README (`tests/test_claims.py`); der Urteilssatz über alle 120 Fälle (`tests/test_verdicts.py`).
* **Oberfläche:** AppTest (jeder Knopf, jede Totzeit, Permalink), Layout, Footer.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `tzl_welt.py`, `tzl_kern.py`, `tzl_bewertung.py` | Aufgabe mit Befehlsschlange, Lernkern, exakte Bewertung |
| `tzl_erzeugen.py` | Vorrechnung aller Kurven → `daten/tzl_daten.npz` |
| `tzl_evaluation.py` | gezeigter Fall, Urteilssatz, Zählungen, Tabellen |
| `tzl_constants.py`, `tzl_presets.py`, `tzl_layout.py`, `tzl_visualization.py` | Messaufbau und Oberfläche |
| `rw_logdaten.py`, `rw_welt.py`, `rw_loeser.py`, `rw_rng.py` | Datenkern der Reihe (Kopien, unverändert) |
| `tools/zahlen.py` | gibt die Messzahlen aus |
| `tests/` | siehe Verifikation |

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Die Kurven neu rechnen: `python tzl_erzeugen.py --prozesse 12` (dauert mehrere Stunden; mit `--zwischenstand DATEI` lässt sich ein abgebrochener Lauf fortsetzen).

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
