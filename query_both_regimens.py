# Query both regimens for CUPS 890250 at ESE Salud Yopal
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

q = """
SELECT 
    a.regimen,
    COUNT(*) as total_atenciones,
    COUNT(DISTINCT c.numero_identificacion) as pacientes_unicos,
    SUM(c.valor_consulta) as valor_total
FROM rips_consultas c
INNER JOIN afiliados_completa a ON c.numero_identificacion = a.numero_identificacion
WHERE c.codigo_prestador LIKE '8500100144%'
  AND c.codigo_consulta = '890250'
GROUP BY a.regimen
ORDER BY total_atenciones DESC
"""
df = pd.read_sql(q, engine)

print("=" * 60)
print("CUPS 890250 - ESE SALUD YOPAL - Por Régimen")
print("=" * 60)
for _, row in df.iterrows():
    print(f"{row['regimen']}: {row['total_atenciones']:,} atenciones | {row['pacientes_unicos']:,} pacientes | ${row['valor_total']:,.0f}")
