import os, re
from pathlib import Path

import pandas as pd
import joblib
from fastapi import APIRouter, Query
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# CARGAR VARIABLES DE ENTORNO
ruta_actual = os.path.dirname(__file__)
ruta_env = os.path.join(ruta_actual, ".env")
load_dotenv(dotenv_path=ruta_env)

# CONEXIÓN BASE DE DATOS
servidor = os.getenv("SERVIDOR")
puerto = os.getenv("PUERTO", "5432")
base_datos = os.getenv("BASEDATOS")
usuario = os.getenv("USUARIO")
contrasena = os.getenv("CONTRASENA")

cadena_conexion = f"postgresql+psycopg2://{usuario}:{contrasena}@{servidor}:{puerto}/{base_datos}"
motor = create_engine(cadena_conexion, pool_pre_ping=True)

# ROUTER DE FASTAPI
router = APIRouter()

# CARGAR MODELO PROPHET
def cargar_modelo(estacion: str):
    ruta_modelo = Path("modelos") / f"modelo_prophet_estacion_{estacion}.pkl"
    if not ruta_modelo.exists():
        return None
    return joblib.load(ruta_modelo)

# ENDPOINT FORECAST
@router.get("/forecast")
def forecast(estacion: str, dias: int = 7):
    """
    Devuelve el pronóstico de temperatura para la estación indicada,
    usando el modelo Prophet previamente entrenado y guardado en /modelos.
    """
    modelo = cargar_modelo(estacion)
    if modelo is None:
        return {"error": f"No existe modelo entrenado para la estación {estacion}"}

     # HOY EN MADRID (SIN ZONA HORARIA PARA PROPHET)
    hoy_madrid = (
        pd.Timestamp.now(tz="Europe/Madrid")
        .normalize()
        .tz_convert(None)
        .to_pydatetime())

    # CREAR FECHAS FUTURAS DESDE HOY
    fechas_futuras = pd.date_range(start=hoy_madrid, periods=dias, freq="D")
    df_futuras = pd.DataFrame({"ds": fechas_futuras})

    # PREDICCIÓN CON PROPHET
    pred = modelo.predict(df_futuras)[["ds", "yhat", "yhat_lower", "yhat_upper"]]

    # FORMATEAR SALIDA
    resultado = [{
            "fecha": fila["ds"].date().isoformat(),
            "temperatura_predicha": round(fila["yhat"], 1),
            "temperatura_minima": round(fila["yhat_lower"], 1),
            "temperatura_maxima": round(fila["yhat_upper"], 1)}
        for fila in pred.to_dict(orient="records")]

    return {"estacion": estacion, "modelo": "prophet", "predicciones": resultado}