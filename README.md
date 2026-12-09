<p align="center"><img src="assets/logo.png" width="160"></p>

# Estadisticas y ciclos planetarios

App en Streamlit: precio mensual de materias primas, media movil ajustable,
angulo Jupiter-Saturno y test de permutacion.

## Ejecutar en local
    pip install -r requirements.txt
    streamlit run app.py

## Ver online (gratis)
1. Sube esta carpeta a GitHub.
2. Entra en share.streamlit.io, conecta tu cuenta de GitHub.
3. Elige el repositorio y el archivo `app.py`, pulsa Deploy.

## Archivos
- `datos.py`: descarga de datos (yfinance). Aqui se anaden FRED, Banco Mundial, etc.
- `analisis.py`: media movil, posiciones planetarias, test de permutacion.
- `app.py`: interfaz.

No subas claves a GitHub: usa `.streamlit/secrets.toml` (ya excluido en `.gitignore`).
