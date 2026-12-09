import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import analisis as an
import datos as dt

st.set_page_config(page_title="Estadisticas y ciclos", layout="wide")

# ---- Marca de agua (assets/logo.png) ----
import base64
from pathlib import Path

def marca_de_agua(ruta="assets/logo.png", opacidad=0.07, tamano="45%"):
    f = Path(__file__).parent / ruta
    if not f.exists():
        return
    b64 = base64.b64encode(f.read_bytes()).decode()
    st.markdown(f"""
    <style>
    .stApp::after {{
        content: ""; position: fixed; inset: 0; z-index: 999; pointer-events: none;
        background: url(data:image/png;base64,{b64}) center / {tamano} no-repeat;
        opacity: {opacidad};
    }}
    </style>""", unsafe_allow_html=True)

marca_de_agua()
st.title("Estadisticas, comercio y ciclos de Jupiter-Saturno")
tab1, tab2 = st.tabs(["Paises exportadores", "Materias primas"])

# ------------------------------------------------------------------ PAISES
with tab1:
    c1, c2 = st.columns(2)
    preset = c1.selectbox("Grupo", list(dt.PRESETS))
    elegidos = c2.multiselect("Paises", list(dt.PAISES),
                              default=dt.PRESETS[preset] or ["China", "Alemania"])
    c3, c4, c5 = st.columns(3)
    anios = c3.slider("Periodo", 1970, 2024, (1990, 2024))
    ventana = c4.slider("Media movil (anios)", 1, 15, 3)
    indice100 = c5.checkbox("Indice base 100 (primer anio)", False)

    metrica = st.selectbox("Indicador", [
        "Exportaciones (USD)", "Importaciones (USD)", "Balanza comercial (X - M)",
        "Exportaciones per capita", "Importaciones per capita",
        "Exportaciones % del PIB", "Cobertura X/M (%)"])

    @st.cache_data(ttl=86400)
    def cargar_paises(codigos, a, b):
        return dt.comercio(list(codigos), a, b)

    if not elegidos:
        st.info("Elige al menos un pais.")
    else:
        codigos = tuple(dt.PAISES[p] for p in elegidos)
        try:
            d = cargar_paises(codigos, anios[0], anios[1])
        except Exception as e:
            st.error(f"No se pudieron descargar los datos: {e}")
            st.stop()

        X, M, POB, XPIB = d["X"], d["M"], d["POB"], d["X_PIB"]
        tabla = {
            "Exportaciones (USD)": X,
            "Importaciones (USD)": M,
            "Balanza comercial (X - M)": X - M,
            "Exportaciones per capita": X / POB,
            "Importaciones per capita": M / POB,
            "Exportaciones % del PIB": XPIB,
            "Cobertura X/M (%)": X / M * 100,
        }[metrica]
        suave = tabla.rolling(ventana, min_periods=1).mean()
        if indice100:
            suave = suave / suave.apply(lambda c: c.dropna().iloc[0] if c.notna().any() else None) * 100

        nombre = {v: k for k, v in dt.PAISES.items()}
        fig = go.Figure()
        for col in suave.columns:
            fig.add_trace(go.Scatter(x=suave.index, y=suave[col], name=nombre.get(col, col)))
        fig.update_layout(height=520, hovermode="x unified",
                          title=f"{metrica} - media movil {ventana} anios")
        st.plotly_chart(fig, use_container_width=True)

        with st.expander("Ver tabla de datos"):
            st.dataframe(suave.rename(columns=nombre).round(2))
            st.download_button("Descargar CSV", suave.rename(columns=nombre).to_csv(),
                               "comercio.csv", "text/csv")

# --------------------------------------------------------- MATERIAS PRIMAS
with tab2:
    s1, s2, s3 = st.columns(3)
    nombre_mp = s1.selectbox("Materia prima", list(dt.MATERIAS))
    inicio = s2.number_input("Desde el ano", 1990, 2020, 2000)
    vent = s3.slider("Media movil (meses)", 3, 60, 12)
    mostrar_ciclo = st.checkbox("Mostrar angulo Jupiter-Saturno", True)

    @st.cache_data(ttl=3600)
    def cargar_mp(simbolo, anio):
        return dt.precio_mensual(simbolo, f"{anio}-01-01")

    try:
        serie = cargar_mp(dt.MATERIAS[nombre_mp], int(inicio))
    except Exception as e:
        st.error(f"No se pudieron descargar los datos: {e}")
        st.stop()

    mm = an.media_movil(serie, vent)
    ciclo = an.ciclos(serie.index)
    filas = 2 if mostrar_ciclo else 1
    fig2 = make_subplots(rows=filas, cols=1, shared_xaxes=True,
                         row_heights=[0.7, 0.3] if mostrar_ciclo else [1.0])
    fig2.add_trace(go.Scatter(x=serie.index, y=serie, name="Precio", opacity=0.5), row=1, col=1)
    fig2.add_trace(go.Scatter(x=mm.index, y=mm, name=f"Media movil {vent}m",
                              line=dict(width=3)), row=1, col=1)
    if mostrar_ciclo:
        fig2.add_trace(go.Scatter(x=ciclo.index, y=ciclo["angulo_JS"],
                                  name="Angulo J-S (grados)"), row=2, col=1)
    fig2.update_layout(height=600, hovermode="x unified")
    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Hay relacion con el ciclo, o es casualidad?")
    if st.button("Calcular test de permutacion"):
        y = an.quitar_tendencia(serie)
        r2, p = an.test_permutacion(y, ciclo["angulo_JS"])
        m1, m2 = st.columns(2)
        m1.metric("R2 (ciclo explica)", f"{r2:.1%}")
        m2.metric("p-valor", f"{p:.3f}")
        if p < 0.05:
            st.warning("p < 0.05: candidato a revisar, confirmalo con datos fuera de muestra.")
        else:
            st.info("p alto: lo observado es compatible con el azar.")
        st.caption("Pocos ciclos en los datos: tomalo como hipotesis, no como prueba.")
