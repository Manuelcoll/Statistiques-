"""Series de Argentina: API de Series de Tiempo de datos.gob.ar (INDEC, BCRA, Ministerios).
Sin clave. Docs: series-tiempo-ar-api-english.readthedocs.io"""
import io

import pandas as pd
import requests

BASE = "https://apis.datos.gob.ar/series/api"

FRECUENCIAS = {"P1D": "diaria", "P1M": "mensual", "P3M": "trimestral",
               "P6M": "semestral", "P1Y": "anual"}


def frecuencia_corta(f: str) -> str:
    for k, v in FRECUENCIAS.items():
        if k in (f or ""):
            return v
    return f or "?"


def buscar(q: str, limite: int = 15) -> list:
    """Busca series por palabras clave. Devuelve una lista de diccionarios."""
    r = requests.get(f"{BASE}/search/", params={"q": q, "limit": limite}, timeout=30)
    r.raise_for_status()
    salida = []
    for it in r.json().get("data", []):
        f, d = it.get("field", {}), it.get("dataset", {})
        if not f.get("id"):
            continue
        salida.append({
            "id": f["id"],
            "titulo": f.get("description") or f.get("title") or f["id"],
            "unidades": f.get("units") or "",
            "frecuencia": f.get("frequency") or "",
            "hasta": f.get("time_index_end") or "",
            "fuente": d.get("source") or d.get("publisher") or "",
        })
    return salida


def serie(ids, inicio: str = "2010-01-01", colapsar: str = None) -> pd.DataFrame:
    """Descarga una o varias series (columnas = ids). Si hay series de distinta
    frecuencia, la API las pasa todas a la mas baja."""
    params = {"ids": ",".join(ids), "format": "csv", "header": "ids",
              "limit": 1000, "start_date": inicio, "sort": "asc"}
    if colapsar:  # para series diarias: pasarlas a mensual (ultimo valor del mes)
        params.update({"collapse": colapsar, "collapse_aggregation": "end_of_period"})
    r = requests.get(f"{BASE}/series/", params=params, timeout=30)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), index_col=0, parse_dates=True)
    if df.empty:
        raise ValueError("La API no devolvio datos para esa serie")
    return df


def variaciones(s: pd.Series):
    """Devuelve (fecha, interanual, vs_promedio_5_anios), en fraccion (0.06 = +6%).
    Compara el ultimo dato con el mismo periodo de los anos anteriores (sin sesgo estacional)."""
    s = s.dropna()
    if len(s) < 3:
        return None
    paso = s.index.to_series().diff().median().days
    n = 12 if paso < 40 else 4 if paso < 120 else 2 if paso < 240 else 1
    ult = s.iloc[-1]
    inter = None
    if len(s) > n and s.iloc[-1 - n] != 0:
        inter = ult / s.iloc[-1 - n] - 1
    previos = [s.iloc[-1 - n * k] for k in range(1, 6) if len(s) > n * k]
    prom5 = None
    if len(previos) >= 2 and sum(previos) != 0:
        prom5 = ult / (sum(previos) / len(previos)) - 1
    return s.index[-1], inter, prom5
