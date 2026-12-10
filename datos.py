"""Descarga de datos. Cada funcion devuelve una serie mensual de pandas."""
import pandas as pd
import yfinance as yf

# Nombre visible -> simbolo de Yahoo Finance
GRUPOS = {
    "Alimentos y ganado": {
        "Trigo": "ZW=F", "Maiz": "ZC=F", "Soja": "ZS=F", "Arroz": "ZR=F", "Avena": "ZO=F",
        "Azucar": "SB=F", "Cafe": "KC=F", "Cacao": "CC=F", "Algodon": "CT=F",
        "Leche (clase III)": "DC=F", "Ganado vivo": "LE=F", "Ganado de engorde": "GF=F",
        "Cerdo magro": "HE=F",
    },
    "Metales y energia": {
        "Cobre": "HG=F", "Oro": "GC=F", "Plata": "SI=F", "Platino": "PL=F",
        "Petroleo WTI": "CL=F", "Petroleo Brent": "BZ=F", "Gas natural": "NG=F",
    },
    "Dolar y divisas": {
        "Indice dolar (DXY)": "DX-Y.NYB", "Euro/USD": "EURUSD=X", "Libra/USD": "GBPUSD=X",
        "USD/Yen": "JPY=X", "USD/Yuan": "CNY=X", "USD/Real": "BRL=X",
        "USD/Peso arg.": "ARS=X", "USD/Peso mex.": "MXN=X", "USD/Peso chil.": "CLP=X",
        "Bitcoin": "BTC-USD",
    },
    "Bolsas": {
        "S&P 500": "^GSPC", "Nasdaq": "^IXIC", "Merval": "^MERV", "Bovespa": "^BVSP",
        "DAX": "^GDAXI", "FTSE 100": "^FTSE", "Nikkei": "^N225", "Shanghai": "000001.SS",
    },
}
ACTIVOS = {n: s for g in GRUPOS.values() for n, s in g.items()}  # nombre -> simbolo Yahoo
MATERIAS = ACTIVOS  # compatibilidad con versiones anteriores


def precio_mensual(simbolo: str, inicio: str = "2000-01-01") -> pd.Series:
    df = yf.download(simbolo, start=inicio, auto_adjust=True, progress=False)
    if df.empty:
        raise ValueError(f"No hay datos para {simbolo}")
    cierre = df["Close"]
    if isinstance(cierre, pd.DataFrame):  # versiones nuevas de yfinance
        cierre = cierre.iloc[:, 0]
    return cierre.resample("ME").last().dropna().rename(simbolo)


# Pendiente: FRED, Banco Mundial, FAOSTAT (anadir aqui mas fuentes)


# ---------- Comercio por pais (Banco Mundial, anual, sin clave) ----------
import requests

PAISES = {
    "Rusia": "RUS", "China": "CHN", "Estados Unidos": "USA", "Argentina": "ARG",
    "Alemania": "DEU", "Mexico": "MEX", "Brasil": "BRA", "Japon": "JPN",
    "Corea del Sur": "KOR", "Francia": "FRA", "Paises Bajos": "NLD", "India": "IND",
    "Reino Unido": "GBR", "Italia": "ITA", "Arabia Saudita": "SAU", "Australia": "AUS",
}

PRESETS = {
    "Mayores exportadores": ["China", "Estados Unidos", "Alemania", "Paises Bajos", "Japon"],
    "Potencias industriales": ["China", "Alemania", "Corea del Sur", "Japon"],
    "Exportadores de materias primas": ["Australia", "Brasil", "Arabia Saudita", "Rusia"],
    "Mi seleccion": [],
}

INDICADORES = {
    "X": "NE.EXP.GNFS.CD",   # exportaciones, USD corrientes
    "M": "NE.IMP.GNFS.CD",   # importaciones, USD corrientes
    "POB": "SP.POP.TOTL",    # poblacion
    "X_PIB": "NE.EXP.GNFS.ZS",  # exportaciones % del PIB
}


def banco_mundial(codigos, indicador, inicio, fin) -> pd.DataFrame:
    """Devuelve DataFrame anio x pais (codigo ISO3)."""
    url = f"https://api.worldbank.org/v2/country/{';'.join(codigos)}/indicator/{indicador}"
    r = requests.get(url, params={"format": "json", "per_page": 20000,
                                  "date": f"{inicio}:{fin}"}, timeout=30)
    r.raise_for_status()
    js = r.json()
    if len(js) < 2 or not js[1]:
        raise ValueError(f"Sin datos para {indicador}")
    df = pd.DataFrame([{"pais": x["countryiso3code"], "anio": int(x["date"]), "valor": x["value"]}
                       for x in js[1]])
    return df.pivot(index="anio", columns="pais", values="valor").sort_index()


def comercio(codigos, inicio, fin) -> dict:
    return {k: banco_mundial(codigos, ind, inicio, fin) for k, ind in INDICADORES.items()}


# ---------- Etiquetas cortas y colores (editables) ----------
ETIQUETA_ISO = {"GBR": "UK"}  # el resto usa su codigo de 3 letras


def etiqueta_pais(iso: str) -> str:
    return ETIQUETA_ISO.get(iso, iso)


# etiqueta -> colores. Un color = linea lisa. Dos colores = el segundo se dibuja
# punteado encima del primero (blanco = trazos blancos). Las letras de la
# leyenda alternan los colores (el blanco se omite en las letras).
COLORES = {
    "RUS": ("#E53935",),                 # rojo
    "CHN": ("#800020",),                 # bordo
    "USA": ("#1F4FE0",),                 # azul fuerte
    "ARG": ("#4FB3F0",),                 # celeste
    "DEU": ("#2E9E3E",),                 # verde
    "MEX": ("#00843D", "#E53935"),       # verde y rojo
    "BRA": ("#22B8A6",),                 # verde agua
    "JPN": ("#E53935", "#FFFFFF"),       # rojo punteado en blanco
    "KOR": ("#3D7FE0", "#FFFFFF"),       # azul punteado en blanco
    "FRA": ("#2E5CB8", "#E53935"),       # azul y rojo
    "NLD": ("#FB8C00",),                 # naranja
    "IND": ("#D4A017",),                 # dorado
    "UK": ("#455A64",),                  # gris oscuro
    "ITA": ("#EC407A",),                 # rosa
    "SAU": ("#795548",),                 # marron
    "AUS": ("#9ACD32",),                 # verde lima
}


def nivel_precios(codigos, inicio, fin) -> pd.DataFrame:
    """Nivel de precios de cada pais frente a EE.UU. (EE.UU. = 100), anual, Banco Mundial.
    Mide cuanto cuesta la misma cesta de consumo en dolares: por debajo de 100 es
    mas barato que en EE.UU., por encima es mas caro."""
    codigos = list(codigos)
    pedir = list(dict.fromkeys(codigos + ["USA"]))
    pli = banco_mundial(pedir, "PA.NUS.PRVT.PLI", inicio, fin)
    if "USA" not in pli.columns:
        raise ValueError("Falta la referencia de EE.UU.")
    rel = pli.div(pli["USA"], axis=0) * 100
    return rel[[c for c in codigos if c in rel.columns]]
