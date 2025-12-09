# Explore facturas_radicadas table in detail
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

print("=" * 80)
print("ANÁLISIS DE TABLA facturas_radicadas")
print("=" * 80)

# Sample data
query = """
SELECT 
    numero_radicacion,
    razon_social,
    factura,
    tipo_regimen,
    modalidad_contrato,
    valor_factura,
    total_glosas,
    total_pagar,
    estado_factura_conciliacion,
    estado_tecnica,
    estado_medica,
    fecha_radicado
FROM facturas_radicadas 
LIMIT 10
"""
df = pd.read_sql(query, engine)
print("\n📋 MUESTRA DE DATOS:")
print(df.to_string())

# Statistics
print("\n" + "=" * 80)
print("ESTADÍSTICAS GENERALES:")
print("=" * 80)

stats_query = """
SELECT 
    COUNT(*) as total_facturas,
    COUNT(DISTINCT razon_social) as prestadores_unicos,
    SUM(valor_factura) as valor_total_facturas,
    SUM(total_glosas) as total_glosas,
    SUM(total_pagar) as total_a_pagar,
    COUNT(DISTINCT estado_factura_conciliacion) as estados_unicos
FROM facturas_radicadas
"""
stats = pd.read_sql(stats_query, engine)
for col in stats.columns:
    val = stats.iloc[0][col]
    if isinstance(val, float):
        print(f"  {col}: ${val:,.2f}")
    else:
        print(f"  {col}: {val}")

# Estados de facturas
print("\n📊 ESTADOS DE FACTURAS:")
estados = pd.read_sql("SELECT estado_factura_conciliacion, COUNT(*) as cantidad FROM facturas_radicadas GROUP BY estado_factura_conciliacion", engine)
for _, row in estados.iterrows():
    print(f"  {row['estado_factura_conciliacion']}: {row['cantidad']}")

# Por prestador
print("\n📊 TOP 10 PRESTADORES POR VALOR FACTURADO:")
prestadores = pd.read_sql("""
    SELECT razon_social, 
           COUNT(*) as facturas, 
           SUM(valor_factura) as total_facturado,
           SUM(total_glosas) as total_glosas
    FROM facturas_radicadas 
    GROUP BY razon_social 
    ORDER BY total_facturado DESC 
    LIMIT 10
""", engine)
for _, row in prestadores.iterrows():
    print(f"  {row['razon_social'][:40]}: ${row['total_facturado']:,.0f} ({row['facturas']} facturas)")
