# Buscar CUPS por descripción
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

# Buscar exodoncia diente temporal
termino = 'exodoncia diente temporal'

print(f"Buscando: {termino}")
print("=" * 60)

# Buscar en cups_codigos
q1 = f"SELECT codigo_interno, descripcion FROM cups_codigos WHERE UPPER(descripcion) LIKE '%EXODONCIA%' AND UPPER(descripcion) LIKE '%TEMPORAL%'"
df1 = pd.read_sql(q1, engine)
print(f"\ncups_codigos: {len(df1)} resultados")
for _, r in df1.iterrows():
    print(f"  {r['codigo_interno']}: {r['descripcion']}")

# Buscar en cups_odontologia
q2 = f"SELECT codigo_cups, servicio FROM cups_odontologia WHERE UPPER(servicio) LIKE '%EXODONCIA%'"
df2 = pd.read_sql(q2, engine)
print(f"\ncups_odontologia: {len(df2)} resultados")
for _, r in df2.iterrows():
    print(f"  {r['codigo_cups']}: {r['servicio']}")
