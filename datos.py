"""Descarga de datos. Cada funcion devuelve una serie mensual de pandas."""
import pandas as pd
import yfinance as yf

# Nombre visible -> simbolo de Yahoo Finance
MATERIAS = {
    "Trigo": "ZW=F",
    "Maiz": "ZC=F",
    "Soja": "ZS=F",
    "Cobre": "HG=F",
    "Petroleo WTI": "CL=F",
    "Oro": "GC=F",
    "Ganado vivo": "LE=F",
}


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
    "China": "CHN", "Alemania": "DEU", "Paises Bajos": "NLD", "Corea del Sur": "KOR",
    "Japon": "JPN", "Singapur": "SGP", "Arabia Saudita": "SAU", "Rusia": "RUS",
    "Noruega": "NOR", "Australia": "AUS", "Brasil": "BRA", "Chile": "CHL",
    "Argentina": "ARG", "Mexico": "MEX", "Estados Unidos": "USA", "Espana": "ESP",
    "Reino Unido": "GBR", "Francia": "FRA", "Italia": "ITA", "India": "IND", "Canada": "CAN",
}

PRESETS = {
    "Mayores exportadores": ["China", "Estados Unidos", "Alemania", "Paises Bajos", "Japon"],
    "Potencias industriales": ["China", "Alemania", "Corea del Sur", "Japon"],
    "Exportadores de materias primas": ["Australia", "Brasil", "Chile", "Arabia Saudita", "Rusia"],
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


# etiqueta -> (color 1, color 2): la linea alterna los dos (solida + punteada)
# y las letras de la etiqueta se pintan alternando los mismos colores.
COLORES = {
    "ARG": ("#74ACDF", "#F6B40E"), "USA": ("#B22234", "#3C3B6E"),
    "CHN": ("#DE2910", "#FFDE00"), "DEU": ("#DD0000", "#FFCE00"),
    "NLD": ("#AE1C28", "#21468B"), "JPN": ("#BC002D", "#555555"),
    "KOR": ("#CD2E3A", "#0047A0"), "SGP": ("#EF3340", "#777777"),
    "SAU": ("#006C35", "#9E9E9E"), "RUS": ("#D52B1E", "#0039A6"),
    "NOR": ("#BA0C2F", "#00205B"), "AUS": ("#00008B", "#E4002B"),
    "BRA": ("#009C3B", "#E6C300"), "CHL": ("#0039A6", "#D52B1E"),
    "MEX": ("#006847", "#CE1126"), "ESP": ("#AA151B", "#F1BF00"),
    "UK": ("#012169", "#C8102E"), "FRA": ("#0055A4", "#EF4135"),
    "ITA": ("#009246", "#CE2B37"), "IND": ("#FF9933", "#138808"),
    "CAN": ("#D80621", "#555555"),
}
