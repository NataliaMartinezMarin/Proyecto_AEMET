import os
from fastapi import FastAPI
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# cargar .env que está en la misma carpeta
ruta_actual = os.path.dirname(__file__)
ruta_env = os.path.join(ruta_actual, ".env")
load_dotenv(dotenv_path=ruta_env)

# leer variables
servidor = os.getenv("SERVIDOR")
puerto = os.getenv("PUERTO", "5432")
base_datos = os.getenv("BASEDATOS")
usuario = os.getenv("USUARIO")
contrasena = os.getenv("CONTRASENA")

# motor de base de datos reutilizable
cadena_conexion = f"postgresql+psycopg2://{usuario}:{contrasena}@{servidor}:{puerto}/{base_datos}"
motor = create_engine(cadena_conexion, pool_pre_ping=True)

# app
app = FastAPI(title="API AEMET", version="0.1")

@app.get("/health")
def health():
    try:
        with motor.connect() as conexion:
            ok = conexion.execute(text("SELECT 1")).scalar() == 1
        return {"estado": "ok" if ok else "error"}
    except Exception as e:
        return {"estado": "error", "detalle": str(e)}

from typing import Optional
from datetime import date
from sqlalchemy import text

@app.get("/observaciones")
def observaciones(
    estacion: str,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    limite: int = 100):
    consulta = text("""
        SELECT
            fecha_obs::date AS fecha,
            estacion_id,
            temp
        FROM aemet.observaciones
        WHERE estacion_id = :estacion
          AND (:desde IS NULL OR fecha_obs::date >= :desde)
          AND (:hasta IS NULL OR fecha_obs::date <= :hasta)
        ORDER BY fecha_obs
        LIMIT :limite
    """)
    params = {"estacion": estacion, "desde": desde, "hasta": hasta, "limite": limite}

    try:
        with motor.connect() as conexion:
            filas = conexion.execute(consulta, params).mappings().all()
        return [dict(f) for f in filas]
    except Exception as e:
        return {"error": str(e)}