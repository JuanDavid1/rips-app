# Simplified search for Tauramena
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

# Get codigo_prestador from contratos
q = "SELECT DISTINCT codigo_prestador FROM contratos WHERE UPPER(razon_social) LIKE '%TAURAMENA%'"
df = pd.read_sql(q, engine)
print(f"Codigos prestador: {df['codigo_prestador'].tolist()}")

cod = df.iloc[0]['codigo_prestador'] if len(df) > 0 else None

if cod:
    print(f"\nBuscando con codigo: {cod}")
    
    # Check each table
    tables = ['rips_consultas', 'rips_procedimientos', 'rips_urgencias', 'rips_hospitalizacion', 'rips_medicamentos']
    
    for t in tables:
        try:
            q = f"SELECT COUNT(*) as c FROM {t} WHERE codigo_prestador = '{cod}'"
            r = pd.read_sql(q, engine)
            c = r.iloc[0]['c']
            print(f"{t}: {c:,}")
        except Exception as e:
            print(f"{t}: Error")
