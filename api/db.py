import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# cargar las variables desde el archivo .env
ruta_actual = os.path.dirname(__file__)
ruta_env = os.path.join(ruta_actual, ".env")
load_dotenv(dotenv_path=ruta_env)

# leer las variables
servidor = os.getenv("SERVIDOR")
puerto = os.getenv("PUERTO")
base_datos = os.getenv("BASEDATOS")
usuario = os.getenv("USUARIO")
contrasena = os.getenv("CONTRASENA")

print("Archivo .env leído desde:", ruta_env)
print("Variables detectadas:", {"SERVIDOR": servidor, "PUERTO": puerto, "BASEDATOS": base_datos, "USUARIO": usuario})

# comprobar si falta alguna variable
faltan = [n for n, v in {
    "SERVIDOR": servidor, "PUERTO": puerto, "BASEDATOS": base_datos,
    "USUARIO": usuario, "CONTRASENA": contrasena
}.items() if not v]

if faltan:
    print("Faltan variables en .env:", faltan)
    raise SystemExit(1)

# crear la cadena de conexión
cadena_conexion = f"postgresql+psycopg2://{usuario}:{contrasena}@{servidor}:{puerto}/{base_datos}"
print("Cadena de conexión (sin contraseña):", f"postgresql+psycopg2://{usuario}:***@{servidor}:{puerto}/{base_datos}")

# probar la conexión
try:
    with create_engine(cadena_conexion).connect() as conexion:
        resultado = conexion.execute(text("SELECT 1")).scalar()
    if resultado == 1:
        print("Conexión a la base de datos establecida correctamente")
    else:
        print("La conexión respondió algo inesperado:", resultado)
except Exception as error:
    print("Error al conectar con la base de datos:", error)