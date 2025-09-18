import os
from datetime import date
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI
from sqlalchemy import create_engine, text
from api.forecast import router as forecast_router

# cargar .env que stá en la misma carpeta
RUTA_ACTUAL = os.path.dirname(__file__)
RUTA_ENV = os.path.join(RUTA_ACTUAL, ".env")
load_dotenv(dotenv_path=RUTA_ENV)

# variables de conexión
SERVIDOR = os.getenv("SERVIDOR")
PUERTO = os.getenv("PUERTO", "5432")
BASEDATOS = os.getenv("BASEDATOS")
USUARIO = os.getenv("USUARIO")
CONTRASENA = os.getenv("CONTRASENA")

# motor de base de datos reutiliable
CADENA = f"postgresql+psycopg2://{USUARIO}:{CONTRASENA}@{SERVIDOR}:{PUERTO}/{BASEDATOS}"
motor = create_engine(CADENA, pool_pre_ping=True)

#  app 
app = FastAPI(title="API AEMET", version="0.1")
app.include_router(forecast_router)

@app.get("/health")
def health():
    try:
        with motor.connect() as conn:
            ok = conn.execute(text("SELECT 1")).scalar() == 1
        return {"estado": "ok" if ok else "error"}
    except Exception as e:
        return {"estado": "error", "detalle": str(e)}

@app.get("/observaciones")
def observaciones(
    estacion: str,
    desde: Optional[date] = None,
    hasta: Optional[date] = None,
    limite: int = 100,
):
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
        with motor.connect() as conn:
            filas = conn.execute(consulta, params).mappings().all()
        return [dict(f) for f in filas]
    except Exception as e:
        return {"error": str(e)}