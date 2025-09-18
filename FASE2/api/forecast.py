import os
import pandas as pd
from fastapi import APIRouter
from sqlalchemy import create_engine, text
from dotenv import load_dotenv
import joblib
from pathlib import Path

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

    # Crear fechas futuras desde hoy
    fechas_futuras = pd.date_range(start=pd.Timestamp.today().normalize(), periods=dias, freq="D")
    df_futuras = pd.DataFrame({"ds": fechas_futuras})

    # Predicción con Prophet
    pred = modelo.predict(df_futuras)[["ds", "yhat", "yhat_lower", "yhat_upper"]]

    # Formatear salida
    resultado = [
        {
            "fecha": fila["ds"].date().isoformat(),
            "temperatura_predicha": round(fila["yhat"], 1),
            "temperatura_minima": round(fila["yhat_lower"], 1),
            "temperatura_maxima": round(fila["yhat_upper"], 1)}
        for fila in pred.to_dict(orient="records")]

    return {
        "estacion": estacion,
        "modelo": "prophet",
        "predicciones": resultado}