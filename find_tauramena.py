# Check all tables for TAURAMENA
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

print("BUSCANDO 'TAURAMENA' EN TODA LA BASE DE DATOS")
print("=" * 60)

# Check prestadores table
try:
    q1 = "SELECT * FROM prestadores WHERE UPPER(razon_social) LIKE '%TAURAMENA%'"
    df1 = pd.read_sql(q1, engine)
    print(f"\n📍 prestadores: {len(df1)} registros")
    if len(df1) > 0:
        print(df1[['codigo_prestador', 'razon_social']].to_string())
except Exception as e:
    print(f"❌ prestadores: {e}")

# Check facturas_radicadas
try:
    q2 = "SELECT DISTINCT razon_social FROM facturas_radicadas WHERE UPPER(razon_social) LIKE '%TAURAMENA%'"
    df2 = pd.read_sql(q2, engine)
    print(f"\n📍 facturas_radicadas: {len(df2)} prestadores únicos")
    if len(df2) > 0:
        print(df2.to_string())
except Exception as e:
    print(f"❌ facturas_radicadas: {e}")

# Check all prestadores in facturas
print("\n" + "=" * 60)
print("TODOS LOS PRESTADORES EN facturas_radicadas:")
q3 = "SELECT DISTINCT razon_social, SUM(total_glosas) as glosas FROM facturas_radicadas GROUP BY razon_social ORDER BY glosas DESC LIMIT 20"
df3 = pd.read_sql(q3, engine)
for _, row in df3.iterrows():
    print(f"  {row['razon_social'][:50]}: ${row['glosas'] or 0:,.0f}")
