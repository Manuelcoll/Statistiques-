"""Media movil, posiciones planetarias y test de permutacion."""
import math

import ephem
import numpy as np
import pandas as pd


def media_movil(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n, min_periods=max(2, n // 2)).mean()


def quitar_tendencia(s: pd.Series) -> pd.Series:
    """Usa el cambio logaritmico anual para evitar correlaciones falsas por tendencia."""
    return np.log(s).diff(12).dropna()


def _lon(planeta, fecha) -> float:
    p = planeta(fecha.strftime("%Y/%m/%d"))
    return float(ephem.Ecliptic(p).lon)  # radianes, geocentrica


def ciclos(fechas) -> pd.DataFrame:
    """Longitud de Jupiter y Saturno y angulo entre ambos (0-360 grados)."""
    filas = []
    for f in fechas:
        j, s = _lon(ephem.Jupiter, f), _lon(ephem.Saturn, f)
        filas.append((f, np.degrees(j), np.degrees(s), np.degrees((j - s) % (2 * np.pi))))
    return pd.DataFrame(filas, columns=["fecha", "jupiter", "saturno", "angulo_JS"]).set_index("fecha")


def _r2_ciclico(y: np.ndarray, angulo_grados: np.ndarray) -> float:
    """R2 de explicar y con seno y coseno del angulo (relacion circular)."""
    a = np.radians(angulo_grados)
    X = np.column_stack([np.ones_like(a), np.sin(a), np.cos(a)])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    return 1 - resid.var() / y.var()


def test_permutacion(y: pd.Series, angulo: pd.Series, n_perm: int = 2000, seed: int = 0):
    """Desplaza circularmente el angulo (conserva su estructura) y compara el R2.
    Devuelve (R2 real, p-valor). Un p alto significa que puede ser casualidad."""
    datos = pd.concat([y, angulo], axis=1, join="inner").dropna()
    yy, aa = datos.iloc[:, 0].values, datos.iloc[:, 1].values
    real = _r2_ciclico(yy, aa)
    rng = np.random.default_rng(seed)
    mayores = sum(_r2_ciclico(yy, np.roll(aa, rng.integers(12, len(aa) - 12))) >= real
                  for _ in range(n_perm))
    return real, (mayores + 1) / (n_perm + 1)


# ---------- Declinacion de los astros ----------
OBLICUIDAD = 23.44  # inclinacion del eje terrestre: limite de los tropicos

# nombre -> (clase de ephem, color, abreviatura)
PLANETAS = {
    "Marte": (ephem.Mars, "#e53935", "MAR"),
    "Jupiter": (ephem.Jupiter, "#fb8c00", "JUP"),
    "Saturno": (ephem.Saturn, "#607d8b", "SAT"),
    "Urano": (ephem.Uranus, "#00acc1", "URA"),
    "Neptuno": (ephem.Neptune, "#3949ab", "NEP"),
    "Pluton": (ephem.Pluto, "#8e24aa", "PLU"),
}


def declinaciones(inicio: str, fin: str, nombres, paso_dias: int = 7) -> pd.DataFrame:
    """Declinacion geocentrica (grados, + norte / - sur) de cada astro, una fila cada paso_dias."""
    fechas = pd.date_range(inicio, fin, freq=f"{paso_dias}D")
    salida = {}
    for n in nombres:
        cuerpo = PLANETAS[n][0]()
        valores = []
        for f in fechas:
            cuerpo.compute(f.strftime("%Y/%m/%d"))
            valores.append(math.degrees(float(cuerpo.dec)))
        salida[n] = valores
    return pd.DataFrame(salida, index=fechas)
