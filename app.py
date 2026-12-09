import base64
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import analisis as an
import datos as dt
import grafico as gr

st.set_page_config(page_title="Estadisticas y ciclos", layout="wide",
                   initial_sidebar_state="collapsed")

# ---- Pantalla fija: sin cabecera, sin margenes, menus en una fila ----
st.markdown("""
<style>
header[data-testid="stHeader"], footer, [data-testid="stToolbar"], #MainMenu {display:none !important;}
.block-container {padding: 0.5rem 0.5rem 0 0.5rem !important; max-width: 100% !important;}
[data-testid="stHorizontalBlock"] {flex-direction: row !important; flex-wrap: nowrap !important; gap: 0.3rem !important;}
[data-testid="stHorizontalBlock"] > div {min-width: 0 !important; flex: 1 1 0 !important; width: auto !important;}
[data-testid="stPopover"], [data-testid="stPopover"] > div, [data-testid="stPopover"] button {width: 100% !important;}
[data-testid="stPopover"] button {font-size: 0.85rem; padding: 0.25rem 0.3rem;}
[data-testid="stVerticalBlock"] {gap: 0.3rem;}
</style>""", unsafe_allow_html=True)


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

# ---- Barra de menus (hamburguesas) ----
m1, m2, m3 = st.columns(3)
nombre_pais = {v: dt.etiqueta_pais(v) for v in dt.PAISES.values()}  # ISO3 -> etiqueta corta

with m1.popover("☰ Datos"):
    modo = st.radio("Fuente", ["Paises (comercio)", "Materias primas"], key="modo")
    if modo.startswith("Paises"):
        metrica = st.selectbox("Indicador", [
            "Exportaciones (USD)", "Importaciones (USD)", "Balanza comercial (X - M)",
            "Exportaciones per capita", "Importaciones per capita",
            "Exportaciones % del PIB", "Cobertura X/M (%)"], key="metrica")
        grupo = st.selectbox("Grupo", list(dt.PRESETS), key="grupo")
        elegidos = st.multiselect("Paises", list(dt.PAISES),
                                  default=dt.PRESETS[grupo] or ["China", "Alemania"],
                                  key=f"paises_{grupo}")
    else:
        materia = st.selectbox("Materia prima", list(dt.MATERIAS), key="materia")

with m2.popover("☰ Periodo"):
    if modo.startswith("Paises"):
        anios = st.slider("Periodo", 1970, 2024, (1990, 2024), key="anios")
        vent = st.slider("Media movil (anios)", 1, 15, 3, key="vent_a")
        indice100 = st.checkbox("Indice base 100 (primer anio)", False, key="i100")
    else:
        inicio = st.slider("Desde el ano", 1990, 2020, 2000, key="inicio")
        vent = st.slider("Media movil (meses)", 1, 60, 12, key="vent_m")


# ---- Datos ----
@st.cache_data(ttl=86400, show_spinner="Cargando datos...")
def cargar_paises(codigos, a, b):
    return dt.comercio(list(codigos), a, b)


@st.cache_data(ttl=3600, show_spinner="Cargando datos...")
def cargar_mp(simbolo, anio):
    return dt.precio_mensual(simbolo, f"{anio}-01-01")


@st.cache_data(show_spinner=False)
def cargar_dec(ini, fin, nombres):
    return an.declinaciones(ini, fin, list(nombres))


serie = None
tenues = ()
try:
    if modo.startswith("Paises"):
        if not elegidos:
            st.info("Abre ☰ Datos y elige al menos un pais.")
            st.stop()
        d = cargar_paises(tuple(dt.PAISES[p] for p in elegidos), anios[0], anios[1])
        X, M, POB, XPIB = d["X"], d["M"], d["POB"], d["X_PIB"]
        tabla = {
            "Exportaciones (USD)": X, "Importaciones (USD)": M,
            "Balanza comercial (X - M)": X - M,
            "Exportaciones per capita": X / POB, "Importaciones per capita": M / POB,
            "Exportaciones % del PIB": XPIB, "Cobertura X/M (%)": X / M * 100,
        }[metrica]
        df = tabla.rolling(vent, min_periods=1).mean()
        if indice100:
            base = df.apply(lambda c: c.dropna().iloc[0] if c.notna().any() else np.nan)
            df = df / base * 100
        df = df.dropna(axis=1, how="all").rename(columns=nombre_pais)
        df.index = pd.to_datetime(df.index.astype(str) + "-07-01")
        etiqueta = f"{metrica} - media movil {vent} anios"
    else:
        serie = cargar_mp(dt.MATERIAS[materia], int(inicio))
        df = pd.DataFrame({"Precio": serie, f"Media {vent}m": an.media_movil(serie, vent)})
        tenues = ("Precio",)
        etiqueta = f"{materia} (USD)"
except Exception as e:
    st.error(f"No se pudieron descargar los datos: {e}")
    st.stop()

# ---- Menu de astros (se dibuja arriba aunque se declare aqui) ----
with m3.popover("☰ Astros"):
    ver_dec = st.checkbox("Panel de declinacion", True, key="ver_dec")
    astros = st.multiselect("Astros", list(an.PLANETAS), default=list(an.PLANETAS), key="astros")
    alto = st.slider("Alto del grafico (px)", 380, 900, 560, step=20, key="alto")
    if serie is not None:
        st.divider()
        if st.button("Test ciclo Jupiter-Saturno", key="test"):
            ciclo = an.ciclos(serie.index)
            r2, p = an.test_permutacion(an.quitar_tendencia(serie), ciclo["angulo_JS"])
            st.metric("R2 (ciclo explica)", f"{r2:.1%}")
            st.metric("p-valor", f"{p:.3f}")
            st.caption("p < 0.05: revisar con datos fuera de muestra. p alto: compatible con el azar.")

# ---- Grafico fijo ----
dec = None
if ver_dec and astros:
    dec = cargar_dec(str(df.index.min().date()), str(df.index.max().date()), tuple(astros))

estilos = dt.COLORES if modo.startswith("Paises") else None
st.markdown(gr.leyenda_html(df.columns, estilos, astros if dec is not None else ()),
            unsafe_allow_html=True)
fig = gr.figura(df, etiqueta, dec=dec, alto=alto, tenues=tenues, estilos=estilos)
st.plotly_chart(fig, config={"displayModeBar": False, "scrollZoom": False})
