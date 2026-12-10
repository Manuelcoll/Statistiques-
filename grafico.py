"""Grafico fijo: serie arriba (con eje derecho opcional) y panel de declinacion abajo."""
import html

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import analisis as an

GRIS = "rgba(128,128,128,0.35)"  # cuadricula
TAM_EJES = 18                    # antes 12: +50%


def leyenda_html(columnas, estilos=None, astros=()):
    """Leyenda compacta de una linea: letras con los colores de cada serie."""
    estilos = estilos or {}
    partes = []
    for c in columnas:
        cols = estilos.get(c)
        if cols:
            cols = [x for x in cols if x.upper() not in ("#FFFFFF", "#FFF")] or cols
            letras = "".join(f'<span style="color:{cols[i % len(cols)]}">{html.escape(ch)}</span>'
                             for i, ch in enumerate(str(c)))
        else:
            letras = html.escape(str(c))
        partes.append(f"<b>{letras}</b>")
    if astros:
        partes.append("│")
        partes += [f'<b style="color:{an.PLANETAS[n][1]}">{an.PLANETAS[n][2]}</b>' for n in astros]
    return ('<div style="font-size:0.8rem;line-height:1.15;margin:0;word-spacing:0.35rem">'
            + " ".join(partes) + "</div>")


def _ejes(fig, tam, filas):
    """Cuadricula gris y numeros de los ejes grandes y en negrita."""
    for fn in (fig.update_xaxes, fig.update_yaxes):
        try:
            fn(tickfont=dict(size=tam, weight="bold"), showgrid=True, gridcolor=GRIS,
               gridwidth=1, zeroline=False)
        except ValueError:  # versiones antiguas de plotly sin 'weight'
            fn(tickfont=dict(size=tam), showgrid=True, gridcolor=GRIS, gridwidth=1, zeroline=False)


def figura(df, etiqueta, dec=None, alto=560, tenues=(), estilos=None, eje_der=(), linea=None):
    """df: DataFrame con indice de fechas. dec: declinaciones o None.
    estilos: {columna: (color1[, color2])}. eje_der: columnas que van al eje derecho
    (precio a la izquierda, cantidad a la derecha)."""
    estilos = estilos or {}
    con_dec = dec is not None and not dec.empty
    doble = len(eje_der) > 0
    specs = [[{"secondary_y": doble}]] + ([[{}]] if con_dec else [])
    fig = make_subplots(rows=2 if con_dec else 1, cols=1, shared_xaxes=True,
                        vertical_spacing=0.03, specs=specs,
                        row_heights=[0.72, 0.28] if con_dec else [1.0])

    def agregar(traza, col):
        kw = {"secondary_y": col in eje_der} if doble else {}
        fig.add_trace(traza, row=1, col=1, **kw)

    for col in df.columns:
        tenue = col in tenues
        cols = estilos.get(col)
        if cols:
            agregar(go.Scatter(x=df.index, y=df[col], name=str(col), mode="lines",
                               line=dict(width=2.5, color=cols[0]), connectgaps=True), col)
            if len(cols) > 1:
                agregar(go.Scatter(x=df.index, y=df[col], mode="lines", hoverinfo="skip",
                                   line=dict(width=2.5, color=cols[1], dash="dash"),
                                   connectgaps=True), col)
        else:
            agregar(go.Scatter(x=df.index, y=df[col], name=str(col), mode="lines",
                               line=dict(width=1 if tenue else 2.5),
                               opacity=0.45 if tenue else 1, connectgaps=True), col)

    if linea is not None:  # linea de referencia (ej: 100 = nivel de EE.UU.)
        fig.add_hline(y=linea, line=dict(color="gray", width=1.5, dash="dot"), row=1, col=1)

    _ejes(fig, TAM_EJES, 2 if con_dec else 1)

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
        fig.update_yaxes(tickfont=dict(size=14), row=2, col=1)

    # cotizaciones a la derecha (como en las plataformas de trading)
    if doble:
        for col in df.columns:
            c = (estilos.get(col) or ("",))[0]
            if c:
                fig.update_yaxes(tickfont_color=c, secondary_y=col in eje_der, row=1, col=1)
        margen = dict(l=62, r=62, t=8, b=26)
    else:
        fig.update_yaxes(side="right", row=1, col=1)
        if con_dec:
            fig.update_yaxes(side="right", row=2, col=1)
        margen = dict(l=8, r=64, t=8, b=26)

    fig.add_annotation(text=etiqueta, xref="paper", yref="paper", x=0.01, y=0.99,
                       xanchor="left", yanchor="top", showarrow=False,
                       font=dict(size=10, color="gray"))
    fig.update_layout(height=alto, margin=margen, hovermode="closest", dragmode=False,
                      showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(fixedrange=True, range=[df.index.min(), df.index.max()])
    fig.update_yaxes(fixedrange=True)
    return fig
