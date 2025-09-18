import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# CARGAR LAS VARIABLES DESDE EL ARCHIVO .ENV
ruta_actual = os.path.dirname(__file__)
ruta_env = os.path.join(ruta_actual, ".env")
load_dotenv(dotenv_path=ruta_env)

# LEER LAS VARIABLES (en minúsculas)
servidor   = os.getenv("SERVIDOR")
puerto     = os.getenv("PUERTO", "5432")
base_datos = os.getenv("BASEDATOS")
usuario    = os.getenv("USUARIO")
contrasena = os.getenv("CONTRASENA")

print("Archivo .env leído desde:", ruta_env)
print("Variables detectadas:", {"SERVIDOR": servidor, "PUERTO": puerto, "BASEDATOS": base_datos, "USUARIO": usuario})

# COMPROBAR SI FALTA ALGUNA VARIABLE
faltan = [n for n, v in {
    "SERVIDOR": servidor, "PUERTO": puerto, "BASEDATOS": base_datos,
    "USUARIO": usuario, "CONTRASENA": contrasena}.items() if not v]
if faltan:
    print("Faltan variables en .env:", faltan)
    raise SystemExit(1)

# CADENA + MOTOR (usar SIEMPRE las minúsculas que acabamos de leer)
cadena_conexion = f"postgresql+psycopg2://{usuario}:{contrasena}@{servidor}:{puerto}/{base_datos}"
print("Cadena de conexión (sin contraseña):", f"postgresql+psycopg2://{usuario}:***@{servidor}:{puerto}/{base_datos}")

motor = create_engine(cadena_conexion, pool_pre_ping=True)

# PROBAR LA CONEXIÓN (opcional)
try:
    with motor.connect() as conexion:
        ok = conexion.execute(text("SELECT 1")).scalar() == 1
    print("Conexión a la base de datos establecida correctamente" if ok else "La conexión respondió algo inesperado")
except Exception as error:
    print("Error al conectar con la base de datos:", error)
    raise