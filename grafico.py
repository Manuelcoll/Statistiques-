"""Grafico fijo: serie arriba y panel de declinacion abajo (estilo estocastico)."""
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import analisis as an


def leyenda_html(columnas, estilos=None, astros=()):
    """Leyenda compacta de una linea: letras con los colores de cada serie."""
    estilos = estilos or {}
    partes = []
    for c in columnas:
        cols = estilos.get(c)
        if cols:
            cols = [x for x in cols if x.upper() not in ("#FFFFFF", "#FFF")] or cols
            letras = "".join(f'<span style="color:{cols[i % len(cols)]}">{ch}</span>'
                             for i, ch in enumerate(str(c)))
        else:
            letras = str(c)
        partes.append(f"<b>{letras}</b>")
    if astros:
        partes.append("│")
        partes += [f'<b style="color:{an.PLANETAS[n][1]}">{an.PLANETAS[n][2]}</b>' for n in astros]
    return ('<div style="font-size:0.8rem;line-height:1.15;margin:0;word-spacing:0.35rem">'
            + " ".join(partes) + "</div>")


def figura(df, etiqueta, dec=None, alto=560, tenues=(), estilos=None):
    """df: DataFrame con indice de fechas. dec: DataFrame de declinaciones o None.
    estilos: {columna: (color1, color2)}; con dos colores la linea se dibuja
    solida en el primero y punteada encima en el segundo."""
    estilos = estilos or {}
    con_dec = dec is not None and not dec.empty
    fig = make_subplots(rows=2 if con_dec else 1, cols=1, shared_xaxes=True,
                        vertical_spacing=0.03,
                        row_heights=[0.72, 0.28] if con_dec else [1.0])

    for col in df.columns:
        tenue = col in tenues
        cols = estilos.get(col)
        if cols:
            fig.add_trace(go.Scatter(x=df.index, y=df[col], name=str(col), mode="lines",
                                     line=dict(width=2.5, color=cols[0]), connectgaps=True),
                          row=1, col=1)
            if len(cols) > 1:
                fig.add_trace(go.Scatter(x=df.index, y=df[col], mode="lines", hoverinfo="skip",
                                         line=dict(width=2.5, color=cols[1], dash="dash"),
                                         connectgaps=True), row=1, col=1)
        else:
            fig.add_trace(go.Scatter(
                x=df.index, y=df[col], name=str(col), mode="lines",
                line=dict(width=1 if tenue else 2.5), opacity=0.45 if tenue else 1,
                connectgaps=True), row=1, col=1)

    if con_dec:
        lim = an.OBLICUIDAD
        for n in dec.columns:
            fig.add_trace(go.Scatter(
                x=dec.index, y=dec[n], name=n, mode="lines",
                line=dict(width=1.4, color=an.PLANETAS[n][1])), row=2, col=1)
        fig.add_hrect(y0=lim, y1=40, fillcolor="gray", opacity=0.13, line_width=0, row=2, col=1)
        fig.add_hrect(y0=-40, y1=-lim, fillcolor="gray", opacity=0.13, line_width=0, row=2, col=1)
        fig.add_hline(y=0, line=dict(color="gray", width=1), row=2, col=1)
        for y in (lim, -lim):
            fig.add_hline(y=y, line=dict(color="gray", width=1, dash="dash"), row=2, col=1)
        fig.update_yaxes(range=[-32, 32], tickvals=[-lim, 0, lim],
                         ticktext=["23°S", "0°", "23°N"], row=2, col=1)

    fig.add_annotation(text=etiqueta, xref="paper", yref="paper", x=0.01, y=0.99,
                       xanchor="left", yanchor="top", showarrow=False,
                       font=dict(size=10, color="gray"))
    fig.update_layout(
        height=alto, margin=dict(l=48, r=8, t=8, b=22),
        hovermode="closest", dragmode=False, showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(fixedrange=True, range=[df.index.min(), df.index.max()])
    fig.update_yaxes(fixedrange=True)
    return fig
