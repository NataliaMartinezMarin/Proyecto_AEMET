import re
from datetime import timedelta

import pandas as pd
from fastapi import APIRouter, Query
from sqlalchemy import text

# REUTILIZA EL MOTOR DE BD
from .db import motor

router = APIRouter()

# HELPERS
MAPA_ESTACION = {
    "madrid": "3195",   # MADRID/RETIRO
    "retiro": "3195"}

def normaliza(s: str) -> str:
    return s.lower().strip()

def detecta_agregado(q: str) -> str:
    q = normaliza(q)
    if re.search(r"\b(max|maxima|máxima)\b", q): return "MAX"
    if re.search(r"\b(min|minima|mínima)\b", q): return "MIN"
    if re.search(r"\b(media|promedio|avg)\b", q): return "AVG"
    return "AVG"

def detecta_estacion(q: str) -> str:
    ql = normaliza(q)
    m = re.search(r"estaci[oó]n\s*(\d{3,6})", ql)
    if m:
        return m.group(1)
    for nombre, est in MAPA_ESTACION.items():
        if nombre in ql:
            return est
    return "3195" 

def detecta_rango_fechas(q: str):
    """
    Devuelve (desde, hasta) como date; soporta hoy/ayer/última semana/últimos N días
    y rangos 'YYYY-MM-DD a YYYY-MM-DD'. Por defecto: última semana (incluye hoy).
    """
    hoy = pd.Timestamp.now("Europe/Madrid").normalize().tz_localize(None).date()
    ql = normaliza(q)

    # RANGO EXPLÍCITO
    m = re.search(r"(\d{4}-\d{2}-\d{2})\s*(?:a|hasta|al|-)\s*(\d{4}-\d{2}-\d{2})", ql)
    if m:
        d1 = pd.to_datetime(m.group(1)).date()
        d2 = pd.to_datetime(m.group(2)).date()
        return (min(d1, d2), max(d1, d2))

    if "hoy" in ql:
        return (hoy, hoy)
    if "ayer" in ql:
        ay = hoy - timedelta(days=1)
        return (ay, ay)

    if "ultima semana" in ql or "última semana" in ql:
        return (hoy - timedelta(days=7), hoy)

    m = re.search(r"(?:ultimos|últimos)\s+(\d+)\s+d[ií]as", ql)
    if m:
        nd = int(m.group(1))
        return (hoy - timedelta(days=nd), hoy)

    return (hoy - timedelta(days=7), hoy)

def sql_agregado_por_dia() -> str:
    # CALCULAR MAX/MIN/AVG SPBRE AGREGADOS DIARIOS 
    return """
    WITH base AS (
      SELECT fecha_obs::date AS fecha, temp
      FROM aemet.observaciones
      WHERE estacion_id = :estacion
        AND fecha_obs::date BETWEEN :desde AND :hasta
        AND temp IS NOT NULL),
    diarios AS (
      SELECT fecha,
             MAX(temp) AS tmax,
             MIN(temp) AS tmin,
             AVG(temp) AS tavg
      FROM base
      GROUP BY fecha)
    SELECT
      CASE :agg
        WHEN 'MAX' THEN MAX(tmax)
        WHEN 'MIN' THEN MIN(tmin)
        ELSE AVG(tavg)
      END AS valor
    FROM diarios;
    """

# ENDPOINTS
@router.get("/ask")
def ask(q: str = Query(..., description="Ej: 'Temperatura máxima en Madrid la última semana'")):
    try:
        agregado = detecta_agregado(q)
        estacion = detecta_estacion(q)
        desde, hasta = detecta_rango_fechas(q)

        sql = text(sql_agregado_por_dia())
        params = {"estacion": estacion, "desde": str(desde), "hasta": str(hasta), "agg": agregado}

        with motor.connect() as conn:
            valor = conn.execute(sql, params).scalar()

        nombres = {"MAX": "Máximo diario registrado", "MIN": "Mínimo diario registrado", "AVG": "Media diaria"}

        if valor is None:
            return {
                "interprete": {"agregado": agregado, "estacion": estacion, "desde": str(desde), "hasta": str(hasta)},
                "respuesta": None,
                "mensaje": "Sin datos en ese rango."}

        return {
            "interprete": {"agregado": agregado, "estacion": estacion, "desde": str(desde), "hasta": str(hasta)},
            "respuesta": {"valor": round(float(valor), 2), "unidad": "°C"},
            "frase": f"{nombres[agregado]} en estación {estacion} entre {desde} y {hasta}: {round(float(valor),2)} °C"}

    except Exception as e:
        return {"error": str(e), "pista": "Revisa la estación, el rango o la conexión a BD."}