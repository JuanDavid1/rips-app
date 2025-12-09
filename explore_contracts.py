# Crear reporte de servicios por tipo de contrato
from sqlalchemy import create_engine
from config import DB_CONNECTION_STRING
import pandas as pd

engine = create_engine(DB_CONNECTION_STRING)

# Buscar servicios cuyo codigo_prestador corresponda a un contrato CAPITA
print("=" * 60)
print("SERVICIOS CON CONTRATO CAPITA:")
print("=" * 60)

# Primero obtener los codigo_habilitacion de contratos CAPITA
df_cap = pd.read_sql("SELECT DISTINCT codigo_habilitacion FROM contratos WHERE modalidad = 'CAPITA'", engine)
codigos_capita = df_cap['codigo_habilitacion'].tolist()
print(f"Códigos con contrato CAPITA: {codigos_capita}")

# Buscar servicios RIPS para esos códigos
if codigos_capita:
    # Construir query para SALUD YOPAL y CAPITA
    query = """
    SELECT 
        r.numero_identificacion,
        r.codigo_consulta as cups,
        r.fecha_consulta,
        r.codigo_prestador,
        p.razon_social as prestador,
        c.modalidad,
        c.numero_contrato
    FROM rips_consultas r
    INNER JOIN prestadores p ON SUBSTRING(r.codigo_prestador, 1, 10) = p.codigo_habilitacion
    INNER JOIN contratos c ON SUBSTRING(r.codigo_prestador, 1, 12) = c.codigo_habilitacion
    WHERE c.modalidad = 'CAPITA'
    AND SUBSTRING(r.codigo_prestador, 1, 10) = '8500100144'
    LIMIT 20
    """
    df = pd.read_sql(query, engine)
    print(f"\nRegistros encontrados: {len(df)}")
    if len(df) > 0:
        print(df.head(10).to_string())
    else:
        # Intentar con join diferente
        print("\nIntentando con join alternativo...")
        query2 = """
        SELECT 
            r.numero_identificacion,
            r.codigo_consulta as cups,
            r.fecha_consulta,
            r.codigo_prestador,
            c.numero_contrato,
            c.modalidad
        FROM rips_consultas r
        INNER JOIN contratos c ON SUBSTRING(r.codigo_prestador, 1, 10) = SUBSTRING(c.codigo_habilitacion, 1, 10)
        WHERE c.modalidad = 'CAPITA'
        AND SUBSTRING(r.codigo_prestador, 1, 10) = '8500100144'
        LIMIT 20
        """
        df2 = pd.read_sql(query2, engine)
        print(f"Registros con join alternativo: {len(df2)}")
        if len(df2) > 0:
            print(df2.head(10).to_string())
