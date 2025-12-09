# Check rips_consultas columns only
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

q = "DESCRIBE rips_consultas"
df = pd.read_sql(q, engine)
print("Columnas de rips_consultas:")
for _, r in df.iterrows():
    print(f"  {r['Field']}: {r['Type']}")
