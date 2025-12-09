# Análisis de glosas - de dónde sale el valor
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

print("=" * 70)
print("ANÁLISIS DE GLOSAS EN facturas_radicadas")
print("=" * 70)

# 1. Estructura de facturas_radicadas
print("\n1. COLUMNAS RELEVANTES:")
q = "DESCRIBE facturas_radicadas"
df = pd.read_sql(q, engine)
cols = ['razon_social', 'valor_factura', 'total_glosas', 'total_pagar', 'estado_factura_conciliacion']
for _, r in df.iterrows():
    if r['Field'] in cols or 'glosa' in r['Field'].lower():
        print(f"   {r['Field']}: {r['Type']}")

# 2. Muestra de datos con glosas
print("\n2. MUESTRA DE FACTURAS CON GLOSAS (top 5):")
q2 = """
SELECT razon_social, factura, valor_factura, total_glosas, total_pagar, estado_factura_conciliacion
FROM facturas_radicadas 
WHERE total_glosas > 0
ORDER BY total_glosas DESC
LIMIT 5
"""
df2 = pd.read_sql(q2, engine)
for _, r in df2.iterrows():
    print(f"\n   Prestador: {r['razon_social'][:40]}")
    print(f"   Factura: {r['factura']}")
    print(f"   Valor Factura: ${r['valor_factura']:,.0f}")
    print(f"   Glosa: ${r['total_glosas']:,.0f}")
    print(f"   A Pagar: ${r['total_pagar']:,.0f}")
    print(f"   Estado: {r['estado_factura_conciliacion']}")

# 3. Top prestadores por glosas
print("\n" + "=" * 70)
print("3. TOP 10 PRESTADORES CON MÁS GLOSAS:")
q3 = """
SELECT razon_social, 
       COUNT(*) as facturas,
       SUM(valor_factura) as valor_total_facturado,
       SUM(total_glosas) as total_glosas,
       SUM(total_pagar) as total_a_pagar
FROM facturas_radicadas 
WHERE total_glosas > 0
GROUP BY razon_social
ORDER BY total_glosas DESC
LIMIT 10
"""
df3 = pd.read_sql(q3, engine)
for _, r in df3.iterrows():
    print(f"\n   {r['razon_social'][:45]}")
    print(f"   Facturas: {r['facturas']:,} | Facturado: ${r['valor_total_facturado']:,.0f} | Glosas: ${r['total_glosas']:,.0f}")
