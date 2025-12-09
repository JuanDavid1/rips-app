# Análisis simple de glosas
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

# Top prestadores con glosas
q = """
SELECT razon_social, 
       COUNT(*) as facturas,
       SUM(total_glosas) as total_glosas
FROM facturas_radicadas 
WHERE total_glosas > 0
GROUP BY razon_social
ORDER BY total_glosas DESC
LIMIT 5
"""
df = pd.read_sql(q, engine)

print("TOP 5 PRESTADORES CON MÁS GLOSAS:")
print("-" * 60)
for _, r in df.iterrows():
    print(f"{r['razon_social'][:40]}: ${r['total_glosas']:,.0f} ({r['facturas']} facturas)")
