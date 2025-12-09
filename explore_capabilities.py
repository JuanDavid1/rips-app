# Explore all tables and their structure for RIPS capabilities
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

print("=" * 80)
print("ANÁLISIS COMPLETO DE LA BASE DE DATOS RIPS")
print("=" * 80)

# Get all tables
query = "SHOW TABLES"
df = pd.read_sql(query, engine)

categories = {
    'RIPS (Servicios)': [],
    'Afiliados': [],
    'Prestadores/Contratos': [],
    'CUPS/CIE10': [],
    'Costos/Facturación': [],
    'Otras': []
}

for _, row in df.iterrows():
    table = row.iloc[0]
    if 'rips_' in table or 'vm_' in table:
        categories['RIPS (Servicios)'].append(table)
    elif 'afil' in table or 'usuario' in table:
        categories['Afiliados'].append(table)
    elif 'prest' in table or 'contrat' in table:
        categories['Prestadores/Contratos'].append(table)
    elif 'cup' in table or 'cie' in table or 'codigo' in table:
        categories['CUPS/CIE10'].append(table)
    elif 'costo' in table or 'fact' in table or 'descuento' in table:
        categories['Costos/Facturación'].append(table)
    else:
        categories['Otras'].append(table)

for cat, tables in categories.items():
    if tables:
        print(f"\n📁 {cat}:")
        for t in tables:
            # Get row count
            try:
                count = pd.read_sql(f"SELECT COUNT(*) as c FROM {t}", engine).iloc[0]['c']
                print(f"   • {t} ({count:,} registros)")
            except:
                print(f"   • {t}")

# Show structure of key tables for cost/discount
print("\n" + "=" * 80)
print("ESTRUCTURA DE TABLAS DE COSTOS:")
print("=" * 80)

cost_tables = ['consolidacion_costos', 'cups_descuentos', 'facturas_radicadas']
for table in cost_tables:
    try:
        desc = pd.read_sql(f"DESCRIBE {table}", engine)
        print(f"\n📊 {table}:")
        for _, col in desc.iterrows():
            print(f"   - {col['Field']}: {col['Type']}")
    except Exception as e:
        print(f"\n❌ {table}: {e}")
