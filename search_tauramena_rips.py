# Search for Tauramena in all RIPS tables
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

# Get Tauramena contract numbers
contratos = ['672025', '662025', '2902025', '3472025']
# Also get the codigo_prestador for Tauramena
q_prest = "SELECT codigo_prestador FROM contratos WHERE UPPER(razon_social) LIKE '%TAURAMENA%' LIMIT 1"
try:
    df_prest = pd.read_sql(q_prest, engine)
    cod_prest = df_prest.iloc[0]['codigo_prestador'] if len(df_prest) > 0 else None
    print(f"Código Prestador Tauramena: {cod_prest}")
except:
    cod_prest = None

print("=" * 60)
print("BUSCANDO HOSPITAL DE TAURAMENA EN TABLAS RIPS")
print("=" * 60)

rips_tables = [
    ('rips_consultas', 'codigo_prestador'),
    ('rips_procedimientos', 'codigo_prestador'),
    ('rips_urgencias', 'codigo_prestador'),
    ('rips_hospitalizacion', 'codigo_prestador'),
    ('rips_medicamentos', 'codigo_prestador'),
    ('rips_otros_servicios', 'codigo_prestador'),
]

for table, col in rips_tables:
    try:
        # Try with numero_contrato
        q_contrato = f"SELECT COUNT(*) as total FROM {table} WHERE numero_contrato IN ('672025', '662025', '2902025', '3472025')"
        df1 = pd.read_sql(q_contrato, engine)
        count1 = df1.iloc[0]['total']
        
        # Try with codigo_prestador if available
        count2 = 0
        if cod_prest:
            try:
                q_prest = f"SELECT COUNT(*) as total FROM {table} WHERE {col} = '{cod_prest}'"
                df2 = pd.read_sql(q_prest, engine)
                count2 = df2.iloc[0]['total']
            except:
                pass
        
        total = max(count1, count2)
        if total > 0:
            print(f"✅ {table}: {total:,} registros")
        else:
            print(f"   {table}: 0 registros")
    except Exception as e:
        print(f"❌ {table}: Error - {str(e)[:50]}")

# Also check prestadores table
print("\n" + "=" * 60)
print("INFO DEL PRESTADOR:")
print("=" * 60)
try:
    q = "SELECT * FROM prestadores WHERE UPPER(razon_social) LIKE '%TAURAMENA%'"
    df = pd.read_sql(q, engine)
    if len(df) > 0:
        for col in df.columns:
            print(f"  {col}: {df.iloc[0][col]}")
    else:
        print("No encontrado en tabla prestadores")
except Exception as e:
    print(f"Error: {e}")
