"""Der Befehl kommt zu spät – Reinforcement Learning mit Totzeit
Sebastian Hanisch - Operations Research und Machine Learning

Ein Lagerroboter lernt, zur Packstation zu fahren; seine Befehle wirken erst 1 bis 3 Schritte später. Verglichen werden drei Umgänge damit. Alle Kurven sind
vorgerechnet (tzl_erzeugen.py).

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import tzl_constants as C
import tzl_evaluation as E
from tzl_layout import dunkles_design, kopf_css
from tzl_presets import init_session_state_defaults, load_permalink_settings, neues_labyrinth, sidebar_presets, sync_query_params
from tzl_visualization import bild

st.set_page_config(page_title="Der Befehl kommt zu spät – Sebastian Hanisch", layout="wide")

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("⏳ Der Befehl kommt zu spät")
st.markdown(
    """
Ein Lagerroboter lernt durch Ausprobieren, zur Packstation zu fahren. Seine Befehle wirken aber erst **ein bis drei Schritte später**:
Während er den nächsten wählt, sind noch ältere **unterwegs**, zum Beispiel „→, ↑“. **Was soll er beim Lernen damit anfangen?**

Unten: **✏️ Rechnen von Hand**, **🔬 Fachteil**, **🚧 Wo die Annahmen enden** und **📐 Mathematische Formulierung**.
"""
)
st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Beispiel zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    d = st.radio("Totzeit (Schritte, bis ein Befehl wirkt)", C.TOTZEITEN, key="d_radio", horizontal=True)
    lab = st.selectbox("Labyrinth", C.LABYRINTHE, key="lab_select", help="Die Nummer ist der Zufalls-Seed, aus dem die Regale gezogen werden.")
    st.button("🎲 Neues Labyrinth", width="stretch", on_click=neues_labyrinth)

sync_query_params({"d_radio": int(d), "lab_select": int(lab)})

fall = E.fall(E.Settings(int(d), int(lab)))

with st.expander("So funktioniert es", expanded=True):
    st.markdown(
        """
Der Roboter fährt in einem Lager mit 8 × 8 Feldern zum Ziel. Jeder Schritt kostet 1, das Ziel bringt 10, und mit 10 % Wahrscheinlichkeit rutscht er zur Seite.
Er führt eine Tabelle mit Werten für jede Richtung und lernt daraus. Die Totzeit ist fest, und er kennt sie. Drei Wege, mit ihr umzugehen:

* **Totzeit ignorieren:** Er tut so, als wirke der Befehl sofort: eine Zeile je Feld, gewählt wird für das Feld, auf dem er gerade steht.
* **Vorausrechnen:** Er überlegt, wo er steht, wenn der neue Befehl wirken wird, und wählt für **dieses** Feld. Was seine Befehle bewirken, lernt er selbst aus den
  Fahrten; einen Lagerplan bekommt er nicht.
* **Befehle merken:** Die Tabelle bekommt für jedes Feld und jede Folge von Befehlen unterwegs eine eigene Zeile.
"""
    )

st.markdown("## 🎯 Ergebnis")
if d == 0:
    spalten, gezeigt = st.columns(3), (E.VORAUS,)
else:
    spalten, gezeigt = st.columns(3), (E.IGNORIEREN, E.VORAUS, E.MERKEN)
for spalte, k in zip(spalten, gezeigt):
    spalte.metric("Ohne Totzeit" if d == 0 else C.UMGANG_NAME[k], E.zahl(fall.frueh[k]), delta=f"nach {E.tausend(C.SCHRITTE)}: {E.zahl(fall.ende[k])}",
                  delta_color="off", delta_arrow="off",
                  help=f"Groß: Rückstand nach {E.tausend(C.FRUEH)} Lernschritten. Klein: nach {E.tausend(C.SCHRITTE)}.")
st.caption(
    f"Groß der **Rückstand** nach {E.tausend(C.FRUEH)} Lernschritten (die senkrechte Linie im Bild), klein nach {E.tausend(C.SCHRITTE)}. "
    "**0 = das Beste, was bei dieser Totzeit möglich ist, 1 = so gut wie zufällige Befehle**, über 1 noch schlechter. Kleiner ist besser."
)
st.plotly_chart(bild(fall), width="stretch", key="kurven")
st.caption(f"Labyrinth {lab}, Totzeit {d}. Jede Linie zeigt an jedem Messpunkt den Median über {int(E.lade()['laeufe'])} Läufe, die sich nur in den Zufallswürfen unterscheiden.")

meldung, satz = E.urteil(fall)
getattr(st, meldung)(satz)

if d > 0:
    bis = E.schritte_bis(int(d))
    z = E.zaehlungen(int(d), C.FRUEH)
    zeiten = ", ".join(f"{C.UMGANG_NAME[k]} ab {E.tausend(bis[k])} Schritten" for k in (E.VORAUS, E.MERKEN, E.IGNORIEREN) if bis[k] is not None)
    nie = " und ".join(C.UMGANG_NAME[k] for k in (E.MERKEN, E.IGNORIEREN) if bis[k] is None)
    if nie:
        zeiten += f"; {nie} bis {E.tausend(C.SCHRITTE)} Schritte nicht"
    st.markdown(
        f"**Über alle {z['labyrinthe']} Labyrinthe** (Totzeit {d}) ist der Rückstand im Mittel unter {E.zahl(C.SCHWELLE)}: {zeiten}. "
        f"Nach {E.tausend(C.FRUEH)} Schritten ist Vorausrechnen in **{z['voraus_vor_ignorieren']} von {z['labyrinthe']}** um mehr als {E.zahl(C.EGAL)} besser als Ignorieren "
        f"und in {z['voraus_vor_merken']} besser als Merken."
    )
    st.markdown(
        f"Auch das **Beste** ist mit Totzeit schlechter als ohne, weil der Roboter am Anfang jeder Fahrt d Schritte warten muss und später auf Rutschen reagiert: Wert am Start im Mittel {E.zahl(E.bester_wert(int(d)), 1)} "
        f"statt {E.zahl(E.bester_wert(0), 1)}. Das kann kein Umgang wegrechnen; der Rückstand misst nur, was darüber hinaus fehlt."
    )
if d == 3:
    lang = {p: m for p, m, _ in E.lange_laeufe()}
    st.markdown(
        f"**Über die Labyrinthe gemittelt ist Befehle merken bei Totzeit 3 nach {E.tausend(C.SCHRITTE)} Schritten noch nicht fertig** (Rückstand "
        f"{E.zahl(E.mittel_ueber_labyrinthe(3)[E.MERKEN][-1])}). In längeren Läufen (Labyrinthe 500 bis 509, je 5 Läufe, Mittel über die Läufe) sind es "
        f"{E.zahl(lang[200000])} nach 200.000 und {E.zahl(lang[400000])} nach 400.000 Schritten."
    )
st.markdown(
    "**Merksatz für dieses Lager:** Kennt der Roboter die Totzeit, lernt er am schnellsten, wenn er vorausrechnet. Alle Befehle unterwegs zu merken geht auch, "
    "braucht aber mit jedem Schritt Totzeit viel mehr Erfahrung."
)

with st.expander("✏️ Rechnen von Hand: Vorhersage und Tabellengröße"):
    S = E.zellen(int(lab))
    st.markdown(
        f"""
**Wie oft trifft die Vorhersage?** Ein Befehl wirkt wie gewollt mit Wahrscheinlichkeit 0,9. Sind d Befehle unterwegs und kennt der Roboter ihre Wirkung richtig,
trifft seine Vorhersage das Feld mindestens dann, wenn keiner rutscht:

| Totzeit d | 1 | 2 | 3 |
|---|---|---|---|
| mindestens $0{{,}}9^d$ | 0,9 | 0,81 | 0,729 |

„Mindestens“, weil auch ein Rutschen auf demselben Feld enden kann, etwa an einem Regal.

**Wie groß wird die Tabelle?** Dieses Labyrinth hat {S} vom Start erreichbare Felder. Je Feld gibt es $4^d$ mögliche Befehlsfolgen unterwegs:

| Totzeit d | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Zeilen beim Merken | {S} | {E.tausend(S * 4)} | {E.tausend(S * 16)} | {E.tausend(S * 64)} |

Dazu kommen die wenigen Zeilen für die ersten d Schritte einer Fahrt, in denen noch nichts unterwegs ist. Vorausrechnen und Ignorieren bleiben bei {S} Zeilen in der Wertetabelle
(Vorausrechnen zählt zusätzlich, wohin seine Befehle führen); jede Zeile muss oft genug besucht werden, bevor ihre Werte stimmen.
"""
    )

with st.expander("🔬 Fachteil: Messung, Voraussetzungen, Literatur"):
    kopf = f"| Totzeit | Umgang | unter {E.zahl(C.SCHWELLE)} ab | nach {E.tausend(C.FRUEH)} | nach {E.tausend(C.SCHRITTE)} | Fahrten, die ankommen | gescheiterte Läufe |"
    zeilen = [kopf, "|---|---|---|---|---|---|---|"]
    for dd in (1, 2, 3):
        for k, (ab, frueh, ende, ankunft, schlecht) in enumerate(E.tabelle(dd)):
            zeilen.append(f"| {dd} | {C.UMGANG_NAME[k]} | {'nicht' if ab is None else E.tausend(ab)} | {E.zahl(frueh)} | {E.zahl(ende)} | {E.von_100(ankunft)} "
                          f"| {E.von_100(schlecht)} |")
    ohne = E.tabelle(0)[E.VORAUS]
    st.markdown(
        f"**Alle Totzeiten, Mittel über 30 Labyrinthe** (Rückstand: je Labyrinth der Median von {int(E.lade()['laeufe'])} Läufen; Ankunft in 64 Schritten und gescheiterte Läufe: Anteil über alle Läufe; gescheitert, "
        f"heißt Rückstand über 0,1; beides nach {E.tausend(C.SCHRITTE)} Schritten). Ohne Totzeit "
        + (f"liegt der Rückstand ab {E.tausend(ohne[0])} Schritten unter {E.zahl(C.SCHWELLE)}." if ohne[0] else f"ist der Rückstand am Ende {E.zahl(ohne[2])}.")
        + "\n\n"
        + "\n".join(zeilen)
    )

    zeilen = ["| Einstellung | Totzeit | ignorieren | vorausrechnen | merken |", "|---|---|---|---|---|"]
    for name, text in (("startwert_0", "Startwert 0 statt −10"), ("klein", "Schrittweite und Zufallsanteil 0,02 statt 0,1"), ("spur_95", "längere Spur (λ = 0,95)")):
        for dd in (1, 2, 3):
            for schritt in (C.FRUEH, C.SCHRITTE):
                werte = [E.variante(name, dd, u, schritt)[0] for u in ("ignorieren", "vorausrechnen", "merken")]
                zeilen.append(f"| {text}, nach {E.tausend(schritt)} | {dd} | " + " | ".join(E.zahl(w) for w in werte) + " |")
    st.markdown(f"**Andere Einstellungen** (Rückstand; je {int(E.lade()['var_laeufe'])} Läufe, sonst wie oben):\n\n" + "\n".join(zeilen))

    zeilen = ["| Totzeit | nur richtig gutschreiben, nach 20.000 | nach 100.000 |", "|---|---|---|"]
    for dd in (1, 2, 3):
        zeilen.append(f"| {dd} | {E.zahl(E.variante('gutschreiben', dd, 'gutschreiben', C.FRUEH)[0])} | {E.zahl(E.variante('gutschreiben', dd, 'gutschreiben', C.SCHRITTE)[0])} |")
    st.markdown(
        "**Vorausrechnen besteht aus zwei Dingen:** den Wert dem Befehl gutschreiben, der wirklich gewirkt hat, und für das vorausberechnete Feld wählen. "
        "Nur das erste (in diesem Lager bei jeder Totzeit hinter dem Ignorieren, vergleiche oben):\n\n" + "\n".join(zeilen)
    )

    zeilen = ["| Rutschen | Totzeit | ignorieren | warten | vorausrechnen (richtiger Plan) |", "|---|---|---|---|---|"]
    for p in (0.0, 0.1, 0.3):
        for dd in (1, 2, 3):
            werte = [E.volles_wissen(dd, p, k)[0] for k in ("ignorieren", "warten", "vorausrechnen")]
            zeilen.append(f"| {E.zahl(p, 1)} | {dd} | " + " | ".join(E.zahl(w, 3) for w in werte) + " |")
    st.markdown(
        "**Mit vollem Wissen, ohne Lernen** (Rückstand; der Roboter kennt Lagerplan und Rutschen). „Warten“ heißt: erst wieder befehlen, wenn nichts mehr unterwegs ist. "
        "Ohne Rutschen ist Vorausrechnen exakt optimal:\n\n" + "\n".join(zeilen)
    )

    zeilen = ["| Lernschritte | " + " | ".join(E.tausend(p) for p, _, _ in E.lange_laeufe()) + " |", "|---|" + "---|" * len(E.lange_laeufe())]
    zeilen.append("| Rückstand, Mittel | " + " | ".join(E.zahl(m) for _, m, _ in E.lange_laeufe()) + " |")
    zeilen.append("| größtes Labyrinth | " + " | ".join(E.zahl(g) for _, _, g in E.lange_laeufe()) + " |")
    st.markdown("**Befehle merken bei Totzeit 3, längere Läufe** (Labyrinthe 500 bis 509, je 5 Läufe; hier das Mittel über die Läufe. Diese zehn sind fürs Merken schwerer als der Durchschnitt):\n\n" + "\n".join(zeilen))

    st.markdown(
        """
**Aufbau.** 8 × 8 Felder, Rutschen quer mit 0,1, Schritt −1, Zielschritt +9, γ = 0,99, höchstens 64 Schritte je Fahrt. Gelernt wird mit SARSA(λ = 0,8),
ersetzende Spuren, Schrittweite 0,1, 10 % zufällige Befehle, Startwert −10. Am Start jeder Fahrt ist nichts unterwegs, am Ziel verfallen offene Befehle.
Jede Politik ist exakt bewertet (lineares Gleichungssystem über Feld und Befehle unterwegs), das Beste durch Politik-Iteration.

**Literatur.** Neu ist hier nichts, gezeigt wird Bekanntes an einem kleinen Fall:

* Walsh, Nouri, Li und Littman (2007), *Planning and Learning in Environments with Delayed Feedback*: Vorausrechnen mit Modell und der erweiterte Zustand, dort für
  **verspätete Beobachtung und Belohnung**; ohne Zufall löst Vorausrechnen den Fall exakt. Für verspätete Befehle ist das hier exakt nachgerechnet.
* Schuitema, Buşoniu, Babuška und Jonker (2010), *Control Delay in Reinforcement Learning for Real-Time Dynamic Systems*: den Wert dem wirkenden Befehl
  gutschreiben. Dort in einem großen Labyrinth (Totzeit 2, 10⁶ Schritte) mindestens doppelt so gut wie gewöhnliches SARSA(λ) bei gleicher Schrittweite; in diesem
  Lager (andere Kennzahl, 100.000 Schritte) liegt es dahinter.
* Derman, Dalal und Mannor (2021), *Acting in Delayed Environments with Non-Stationary Markov Policies*: Vorausrechnen als Lernverfahren.

Verwandt: [Wie weit zurück?](https://github.com/sebastianhanisch-net/gedaechtnis-fenster-demo) (sich die eigenen Züge merken),
[Die Leitung mitrechnen](https://github.com/sebastian-hanisch/leitung-mitrechnen-demo) (Ware unterwegs beim Bestellen),
[SARSA(λ)](https://github.com/sebastianhanisch-net/sarsa-lambda-demo) (die Spur, mit der hier gelernt wird).
"""
    )

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie nicht gilt |
|---|---|
| **Totzeit fest und bekannt** | Unbekannte oder schwankende Totzeit ist nicht gemessen; Vorausrechnen braucht die richtige Zahl. |
| **Verspätet ist der Befehl** | Verspätete Beobachtung gilt in der Literatur als gleichwertig; hier nicht gemessen. |
| **Ein Lager-Typ:** 8 × 8, Rutschen 0,1, Schritt −1, Ziel +10 | Alle Zahlen gelten nur dafür. Größere Lager sind nicht gemessen; dort wächst die Tabelle beim Merken weiter. |
| **Diese Lernwerte** (Schrittweite 0,1, 10 % Zufall, Startwert −10) | Wie weit Ignorieren zurückbleibt und wie spät Merken aufholt, hängt daran (Tabelle im Fachteil). |
| **Tabelle statt neuronales Netz** | Ein Netz kann zwischen Befehlsfolgen verallgemeinern; davon zeigt diese Demo nichts. |
"""
)

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe:** Gegeben sind Felder $s$, vier Befehle $a$ und eine feste Totzeit $d$. Gesucht ist, was nach möglichst wenigen Lernschritten gut fährt.

| Symbol | Bedeutung |
|---|---|
| $s$ | Feld, auf dem der Roboter steht |
| $b = (a_1, \dots, a_d)$ | Befehle unterwegs, $a_1$ wirkt als Nächstes |
| $\gamma = 0{,}99$ | Gewicht der Zukunft |
| $\lambda = 0{,}8$, $\alpha = 0{,}1$ | Spurlänge und Schrittweite |

**Das wahre Problem.** Zustand $(s, b)$. Der Befehl $a_1$ bewegt den Roboter (mit Rutschen), der neue Befehl $a$ wird hinten angestellt:

$$(s, (a_1, \dots, a_d)) \xrightarrow{a} (s', (a_2, \dots, a_d, a)), \qquad s' \sim P(\cdot \mid s, a_1)$$

**Merken** lernt $Q((s,b), a)$. **Ignorieren** lernt $Q(s, a)$, als wirkte $a$ sofort. **Vorausrechnen** lernt $Q(s, a_1)$ und wählt für das Feld $\hat s = f(\dots f(f(s, a_1), a_2) \dots, a_d)$,
wobei $f(x, a)$ das bisher am häufigsten gesehene Folgefeld ist.

**Lernschritt** (SARSA(λ)): Fehler $\delta = r + \gamma Q(x', a') - Q(x, a)$, verteilt auf die zuletzt besuchten Paare mit Gewicht $(\gamma\lambda)^{\text{Alter}}$.
Am Ziel zählt die Zukunft 0; wird eine Fahrt nach 64 Schritten abgebrochen, steht statt $Q(x', a')$ der beste Wert $\max_{a'} Q(x', a')$.

**Kennzahl.** $\text{Rückstand}(\pi) = \dfrac{V^*_d - V^\pi}{V^*_d - V^{\text{zufall}}_d}$, alle drei Werte exakt am Start, für die Totzeit $d$.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
