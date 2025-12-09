# Search with correct codigo_habilitacion
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

# Tauramena codigo_habilitacion
cod = '854100008001'
cod_short = '8541000080'  # 10 digits version

print(f"Buscando Hospital Tauramena")
print(f"Codigo 12 digitos: {cod}")
print(f"Codigo 10 digitos: {cod_short}")
print("=" * 50)

tables = [
    'rips_consultas', 
    'rips_procedimientos', 
    'rips_urgencias', 
    'rips_hospitalizacion', 
    'rips_medicamentos'
]

for t in tables:
    try:
        # Try 12 digit
        q1 = f"SELECT COUNT(*) as c FROM {t} WHERE codigo_prestador = '{cod}'"
        r1 = pd.read_sql(q1, engine)
        c1 = r1.iloc[0]['c']
        
        # Try 10 digit
        q2 = f"SELECT COUNT(*) as c FROM {t} WHERE codigo_prestador = '{cod_short}'"
        r2 = pd.read_sql(q2, engine)
        c2 = r2.iloc[0]['c']
        
        # Try LIKE
        q3 = f"SELECT COUNT(*) as c FROM {t} WHERE codigo_prestador LIKE '%854100008%'"
        r3 = pd.read_sql(q3, engine)
        c3 = r3.iloc[0]['c']
        
        total = max(c1, c2, c3)
        if total > 0:
            print(f"✅ {t}: {total:,} registros")
        else:
            print(f"   {t}: 0")
    except Exception as e:
        print(f"❌ {t}: {str(e)[:40]}")

# Also check what codigo_prestador look like
print("\n" + "=" * 50)
print("MUESTRA DE codigo_prestador en rips_consultas:")
q = "SELECT DISTINCT codigo_prestador FROM rips_consultas LIMIT 10"
df = pd.read_sql(q, engine)
for r in df['codigo_prestador'].values:
    print(f"  {r}")
