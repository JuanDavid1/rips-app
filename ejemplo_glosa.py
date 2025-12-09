# Ver muestra de factura con glosa
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

# Una factura de ejemplo con glosa alta
q = """
SELECT factura, razon_social, valor_factura, total_glosas, total_pagar
FROM facturas_radicadas 
WHERE total_glosas > 100000000
ORDER BY total_glosas DESC
LIMIT 3
"""
df = pd.read_sql(q, engine)

print("EJEMPLO DE FACTURAS CON GLOSAS ALTAS:")
print("=" * 70)
for i, r in df.iterrows():
    print(f"\nFactura: {r['factura']}")
    print(f"Prestador: {r['razon_social']}")
    print(f"Valor Factura: ${r['valor_factura']:,.0f}")
    print(f"Glosa: ${r['total_glosas']:,.0f}")
    print(f"A Pagar: ${r['total_pagar']:,.0f}")
    print(f"% Glosado: {(r['total_glosas']/r['valor_factura']*100):.1f}%")
