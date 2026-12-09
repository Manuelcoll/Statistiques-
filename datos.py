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
}

PRESETS = {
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
