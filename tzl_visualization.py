"""Das eine Bild: Rückstand über die Lernschritte, je Umgang eine Linie."""

import plotly.graph_objects as go

import tzl_constants as C


def bild(fall):
    fig = go.Figure()
    for k in ((1,) if fall.d == 0 else (0, 1, 2)):
        name = "ohne Totzeit (alle drei gleich)" if fall.d == 0 else C.UMGANG_NAME[k]
        fig.add_trace(go.Scatter(
            x=fall.punkte, y=fall.kurven[k], mode="lines", name=name,
            line=dict(color=C.UMGANG_FARBE[k], dash=C.UMGANG_STRICH[k], width=2.5),
            hovertemplate="Nach %{x} Schritten: Rückstand %{y:.2f}<extra>" + name + "</extra>",
        ))
    oben = max(1.2, float(fall.kurven.max()) * 1.05)
    fig.add_hline(y=1.0, line=dict(color="rgba(128,128,128,0.6)", dash="dot"), annotation_text="wie zufällige Befehle", annotation_position="bottom right")
    fig.add_vline(x=C.FRUEH, line=dict(color="rgba(128,128,128,0.45)", width=1))
    fig.update_layout(
        height=440, margin=dict(l=10, r=10, t=10, b=10), showlegend=True,
        legend=dict(orientation="h", yanchor="top", y=-0.2, x=0),
        xaxis=dict(title="Lernschritte des Roboters", fixedrange=True, range=[0, int(fall.punkte[-1])]),
        yaxis=dict(title="Rückstand (0 = bestmöglich)", fixedrange=True, range=[-0.03, oben]),
    )
    return fig
