# Script para explorar la estructura de la base de datos
from sqlalchemy import create_engine, text
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)
conn = engine.connect()

# Buscar TODOS los prestadores para ver cual es SALUD YOPAL
print("=" * 60)
print("BUSCAR ESE SALUD YOPAL O SIMILAR:")
print("=" * 60)
queries = [
    "SELECT razon_social, codigo_habilitacion FROM prestadores WHERE UPPER(razon_social) LIKE '%SALUD%YOPAL%'",
    "SELECT razon_social, codigo_habilitacion FROM prestadores WHERE UPPER(razon_social) LIKE '%ESE%' AND UPPER(razon_social) LIKE '%YOPAL%'",
    "SELECT razon_social, codigo_habilitacion FROM prestadores WHERE codigo_habilitacion LIKE '850010%' LIMIT 20"
]
for q in queries:
    print(f"\n{q}")
    result = conn.execute(text(q))
    for row in result:
        print(f"  {row[1]}: {row[0]}")

# Generar el reporte COMPLETO para cualquier IPS asignada que tenga CUPS 890250
print("\n" + "=" * 60)
print("TOTAL REGISTROS CUPS 890250, SUBSIDIADO, 2025:")
print("=" * 60)

query = """
    SELECT COUNT(*) as total
    FROM rips_consultas r
    INNER JOIN afiliados_completa a ON r.numero_identificacion = a.numero_identificacion
    WHERE r.codigo_consulta = '890250'
    AND a.regimen = 'SUBSIDIADO'
    AND r.fecha_consulta BETWEEN '2025-01-01' AND '2025-10-31'
"""
result = conn.execute(text(query))
for row in result:
    print(f"Total sin filtro de IPS: {row[0]}")

# Probar con codigo 850010014401 completo (12 dígitos)
print("\n" + "=" * 60)
print("CON IPS ASIGNADA 850010014401 (12 dígitos):")
print("=" * 60)
query = """
    SELECT COUNT(*) as total
    FROM rips_consultas r
    INNER JOIN afiliados_completa a ON r.numero_identificacion = a.numero_identificacion
    WHERE r.codigo_consulta = '890250'
    AND a.regimen = 'SUBSIDIADO'
    AND r.fecha_consulta BETWEEN '2025-01-01' AND '2025-10-31'
    AND a.codigo_prestador = '850010014401'
"""
result = conn.execute(text(query))
for row in result:
    print(f"Total con IPS 850010014401: {row[0]}")

# Ver nombre de esta IPS
print("\nNombre de esta IPS:")
result = conn.execute(text("SELECT razon_social FROM prestadores WHERE codigo_habilitacion = '8500100144'"))
for row in result:
    print(f"  {row[0]}")

conn.close()
