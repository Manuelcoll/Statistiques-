import base64
import html
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import analisis as an
import argentina as ar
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


ANIO_ACTUAL = pd.Timestamp.today().year


# ---- Funciones con cache ----
@st.cache_data(ttl=86400, show_spinner="Cargando datos...")
def cargar_paises(codigos, a, b):
    return dt.comercio(list(codigos), a, b)


@st.cache_data(ttl=86400, show_spinner="Cargando datos...")
def cargar_pli(codigos, a, b):
    return dt.nivel_precios(list(codigos), a, b)


@st.cache_data(ttl=3600, show_spinner="Cargando datos...")
def cargar_mp(simbolo, anio):
    return dt.precio_mensual(simbolo, f"{anio}-01-01")


@st.cache_data(ttl=3600, show_spinner=False)
def buscar_ar(q):
    return ar.buscar(q)


@st.cache_data(ttl=3600, show_spinner="Cargando datos...")
def cargar_ar(ids, inicio, colapsar):
    return ar.serie(list(ids), inicio, colapsar)


@st.cache_data(show_spinner=False)
def cargar_dec(ini, fin, nombres):
    return an.declinaciones(ini, fin, list(nombres))


# ---- Barra de menus (hamburguesas) ----
m1, m2, m3 = st.columns(3)
nombre_pais = {v: dt.etiqueta_pais(v) for v in dt.PAISES.values()}  # ISO3 -> etiqueta corta

with m1.popover("☰ Datos"):
    modo = st.radio("Fuente", ["Paises (comercio)", "Mercados", "Argentina"], key="modo")
    if modo.startswith("Paises"):
        metrica = st.selectbox("Indicador", [
            "Exportaciones (USD)", "Importaciones (USD)", "Balanza comercial (X - M)",
            "Exportaciones per capita", "Importaciones per capita",
            "Exportaciones % del PIB", "Cobertura X/M (%)",
            "Nivel de precios vs EE.UU. (=100)"], key="metrica")
        grupo = st.selectbox("Grupo", list(dt.PRESETS), key="grupo")
        elegidos = st.multiselect("Paises", list(dt.PAISES),
                                  default=dt.PRESETS[grupo] or ["China", "Alemania"],
                                  key=f"paises_{grupo}")
    elif modo == "Mercados":
        grupo_m = st.selectbox("Categoria", list(dt.GRUPOS), key="grupo_m")
        activo = st.selectbox("Activo (eje izq.)", list(dt.GRUPOS[grupo_m]), key=f"act_{grupo_m}")
        comparar = st.selectbox("Comparar con (eje der.)", ["(ninguno)"] + list(dt.ACTIVOS),
                                key="comparar")
        st.caption("Precios de Yahoo Finance (cierre mensual).")
    else:
        st.caption("Busca una serie oficial y mandala al eje izquierdo (ej: precio) "
                   "o derecho (ej: cantidad) para compararlas en el mismo grafico.")
        q = st.text_input("Buscar serie", key="arg_q", placeholder="ej: exportaciones carne")
        res = []
        if q.strip():
            try:
                res = buscar_ar(q.strip())
            except Exception as e:
                st.warning(f"No se pudo buscar: {e}")
            if not res and q.strip():
                st.caption("Sin resultados. Prueba con otras palabras.")
        if res:
            i = st.selectbox(
                "Resultados", range(len(res)), key="arg_sel",
                format_func=lambda k: f"{res[k]['titulo'][:60]} · {res[k]['unidades'][:18]} · "
                                      f"{ar.frecuencia_corta(res[k]['frecuencia'])}")
            b1, b2 = st.columns(2)
            if b1.button("→ Eje izq.", key="to_a"):
                st.session_state["arg_a"] = res[i]
            if b2.button("→ Eje der.", key="to_b"):
                st.session_state["arg_b"] = res[i]
        for k, lado in (("arg_a", "Izq."), ("arg_b", "Der.")):
            s = st.session_state.get(k)
            st.caption(f"**{lado}:** {s['titulo'][:70] if s else '—'}")
        if st.button("Quitar series", key="quitar"):
            st.session_state.pop("arg_a", None)
            st.session_state.pop("arg_b", None)
        st.caption("Datos oficiales (INDEC, BCRA, ministerios). Los recientes son "
                   "provisorios y se revisan.")

with m2.popover("☰ Periodo"):
    if modo.startswith("Paises"):
        anios = st.slider("Periodo", 1970, ANIO_ACTUAL, (1990, ANIO_ACTUAL), key="anios")
        vent = st.slider("Media movil (anios)", 1, 15, 3, key="vent_a")
        indice100 = st.checkbox("Indice base 100 (primer anio)", False, key="i100")
    elif modo == "Mercados":
        inicio = st.slider("Desde el ano", 1990, 2020, 2000, key="inicio")
        vent = st.slider("Media movil (meses)", 1, 60, 12, key="vent_m")
    else:
        desde = st.slider("Desde el ano", 1990, ANIO_ACTUAL, 2015, key="ar_desde")
        suavizar = st.slider("Suavizar (periodos)", 1, 12, 1, key="ar_suav")

with m3.popover("☰ Astros"):
    ver_dec = st.checkbox("Panel de declinacion", True, key="ver_dec")
    astros = st.multiselect("Astros", list(an.PLANETAS), default=list(an.PLANETAS), key="astros")
    alto = st.slider("Alto del grafico (px)", 380, 900, 560, step=20, key="alto")
    if modo == "Mercados":
        st.divider()
        if st.button("Test ciclo Jupiter-Saturno", key="test"):
            try:
                s_test = cargar_mp(dt.ACTIVOS[activo], int(inicio))
                ciclo = an.ciclos(s_test.index)
                r2, p = an.test_permutacion(an.quitar_tendencia(s_test), ciclo["angulo_JS"])
                st.metric("R2 (ciclo explica)", f"{r2:.1%}")
                st.metric("p-valor", f"{p:.3f}")
                st.caption("p < 0.05: revisar con datos fuera de muestra. p alto: compatible con el azar.")
            except Exception as e:
                st.warning(f"No se pudo calcular: {e}")

# ---- Datos del grafico ----
tenues, estilos, eje_der, resumen, linea_ref = (), None, (), "", None
try:
    if modo.startswith("Paises"):
        if not elegidos:
            st.info("Abre ☰ Datos y elige al menos un pais.")
            st.stop()
        if metrica.startswith("Nivel de precios"):
            codigos = [dt.PAISES[p] for p in elegidos]
            tabla = cargar_pli(tuple(codigos), anios[0], anios[1])
            linea_ref = 100
        else:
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
        df = df.dropna(axis=1, how="all").dropna(how="all").rename(columns=nombre_pais)
        df.index = pd.to_datetime(df.index.astype(str) + "-07-01")
        etiqueta = f"{metrica} - media movil {vent} anios"
        estilos = dt.COLORES

    elif modo == "Mercados":
        serie = cargar_mp(dt.ACTIVOS[activo], int(inicio))
        if comparar != "(ninguno)" and comparar != activo:
            serie_b = cargar_mp(dt.ACTIVOS[comparar], int(inicio))
            df = pd.concat({activo: an.media_movil(serie, vent),
                            comparar: an.media_movil(serie_b, vent)}, axis=1).dropna(how="all")
            estilos = {activo: ("#4FB3F0",), comparar: ("#F6A800",)}
            eje_der = (comparar,)
            etiqueta = f"{activo} (izq.) vs {comparar} (der.) - media {vent}m"
        else:
            df = pd.DataFrame({"Precio": serie, f"Media {vent}m": an.media_movil(serie, vent)})
            tenues = ("Precio",)
            etiqueta = activo

    else:
        sa, sb = st.session_state.get("arg_a"), st.session_state.get("arg_b")
        elegidas = [x for x in (sa, sb) if x]
        if not elegidas:
            st.info("Abre ☰ Datos → Argentina, busca una serie (ej: exportaciones carne, "
                    "litio, soja) y mandala a un eje.")
            st.stop()
        ids = tuple(dict.fromkeys(x["id"] for x in elegidas))  # sin repetidos
        colapsar = "month" if any("P1D" in (x["frecuencia"] or "") for x in elegidas) else None
        df = cargar_ar(ids, f"{desde}-01-01", colapsar)
        etiquetas, colores = [], ["#4FB3F0", "#F6A800"]
        for pref, x in (("A", sa), ("B", sb)):
            if x and x["id"] in ids and len(etiquetas) < len(ids):
                etiquetas.append(f"{pref}: {x['titulo'][:26]}")
        df.columns = etiquetas[:len(df.columns)]
        df = df.dropna(how="all")
        if suavizar > 1:
            df = df.rolling(suavizar, min_periods=1).mean()
        estilos = {e: (colores[i],) for i, e in enumerate(df.columns)}
        if sa and sb and len(df.columns) == 2:
            eje_der = (df.columns[1],)
        etiqueta = "Argentina · datos.gob.ar"
        # resumen: ¿subio o bajo?
        lineas = []
        for col in df.columns:
            v = ar.variaciones(df[col])
            if not v:
                continue
            fecha, inter, p5 = v

            def fmt(x):
                if x is None:
                    return "s/d"
                color = "#2e9e3e" if x >= 0 else "#e53935"
                return f'<span style="color:{color}">{"▲" if x >= 0 else "▼"} {x:+.1%}</span>'
            lineas.append(f"<b>{html.escape(col[:2])}</b> {fecha:%m/%Y}: {fmt(inter)} interanual · "
                          f"{fmt(p5)} vs prom. 5 anios")
        resumen = ('<div style="font-size:0.75rem;line-height:1.2">' + "<br>".join(lineas) + "</div>"
                   if lineas else "")
except Exception as e:
    st.error(f"No se pudieron descargar los datos: {e}")
    st.stop()

# ---- Grafico fijo ----
dec = None
if ver_dec and astros:
    dec = cargar_dec(str(df.index.min().date()), str(df.index.max().date()), tuple(astros))

st.markdown(gr.leyenda_html(df.columns, estilos, astros if dec is not None else ()),
            unsafe_allow_html=True)
if resumen:
    st.markdown(resumen, unsafe_allow_html=True)
fig = gr.figura(df, etiqueta, dec=dec, alto=alto, tenues=tenues, estilos=estilos,
                 eje_der=eje_der, linea=linea_ref)
st.plotly_chart(fig, config={"displayModeBar": False, "scrollZoom": False})
