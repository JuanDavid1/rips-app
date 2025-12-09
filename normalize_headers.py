import pandas as pd
import os

# --- CONFIGURATION ---
DATA_DIR = r"C:\laragon\www\word\data"
TARGET_FILE = os.path.join(DATA_DIR, "ANEXO 2 RED SALUD CASANARE E.S.E. OK.xlsx")
OUTPUT_FILE = os.path.join(DATA_DIR, "ANEXO 2 RED SALUD CASANARE E.S.E. NORMALIZADO.xlsx")

# Standard headers (from BASE DE DATOS DESCUENTOS CAPRESOCA.xlsx - Hoja1)
# We use this list to order columns. Extra columns will be appended after these.
STANDARD_HEADERS = [
    'Régimen', 'Tipo de Identificacion del Prestador', 'NIT_IPS_PRESTADOR', 'Contrato', 
    'Nombre del prestador', 'DESCRIPCION_CIUDAD_PRESTADOR', 'DANE_Prestador', 'PERIODO', 
    'CUPS', 'Descripción CUPS', 'AMBITO', 'COD_DX', 'Origen', 'Tipo_Servicio', 'Servicio', 
    'Descripción servicio', 'DANE_USUARIO', 'DESCRIPCION_CIUDAD_USUARIO', 'TIPO_DOC', 
    'NUMERO_IDENTIFICACION_USUARIO', 'Nombre_Usuario', 'F_NACTO', 'EDAD', 'REGIMEN_USUARIO', 
    'Factura', 'Estado_Factura', 'VR_FACTURADO_CONCEPTO', 'FECHA_DE_RADICACION', 
    'Mes_Radicacion_Num', 'Año_Radicacion', 'FECHA_PRESTACION', 'Mes_Atencion_Num', 
    'Año_Atencion', 'NIT PRESTADOR CAPITA', 'NOMBRE_INSTITUCION', 'LLAVE_UNICA', 
    'LLAVE_ALTA_COMPLEJIDAD', 'LLAVE_INTERNACION', 'LLAVE_URGENCIAS', 'FUENTE', 
    'TIPO RECOBRO', 'APLICA RECOBRO', 'RECOBRO A VALOR FACTURA (TIPO 1)', 
    'RECOBRO A VALOR NT (TIPO 2)', 'RECOBRO A VALOR FACTURA (TIPO 3)', 'CAUSAL', 
    'OBSERVACIONES AUDITORÍA'
]

# Mappings for specific sheets
MAPPINGS = {
    "HOSPITALIZACION": {
        "TIPO_IDENTIFICACION": "TIPO_DOC",
        "NUMERO_IDENTIFICACION": "NUMERO_IDENTIFICACION_USUARIO",
        "NOMBRE_COMPLETO": "Nombre_Usuario",
        "EDAD": "EDAD",
        "FACTURA": "Factura",
        "NIT_INSTITUCION": "NIT_IPS_PRESTADOR",
        "RAZON_SOCIAL": "Nombre del prestador",
        "VALOR_PROCEDIMIENTOS": "VR_FACTURADO_CONCEPTO",
        "FECHA_INGRESO": "FECHA_PRESTACION",
        "CIUDAD_INSTITUCION": "DESCRIPCION_CIUDAD_PRESTADOR",
        "DIAGNOSTICO_SALIDA": "COD_DX",
        "CODIGOS_CUPS": "CUPS"
    },
    "ODONTOLOGIA": {
        "TIPO_IDENTIFICACION": "TIPO_DOC",
        "NUMERO_IDENTIFICACION": "NUMERO_IDENTIFICACION_USUARIO",
        "NOMBRE_PACIENTE": "Nombre_Usuario",
        "NUMERO_FACTURA": "Factura",
        "CODIGO_PRESTADOR": "NIT_IPS_PRESTADOR",
        "NOMBRE_PRESTADOR": "Nombre del prestador",
        "VALOR_NETO_PAGAR": "VR_FACTURADO_CONCEPTO",
        "FECHA_CONSULTA": "FECHA_PRESTACION",
        "CODIGO_CONSULTA": "CUPS",
        "NOMBRE_SERVICIO": "Descripción servicio",
        "DIAGNOSTICO_PRINCIPAL": "COD_DX"
    },
    "TRASLADO": {
        "TIPO_DOCUMENTO": "TIPO_DOC",
        "NUMERO_DOCUMENTO": "NUMERO_IDENTIFICACION_USUARIO",
        "NOMBRE_AFILIADO": "Nombre_Usuario",
        "NO_FACTURA": "Factura",
        "NIT_PRESTADOR": "NIT_IPS_PRESTADOR",
        "NOMBRE_PRESTADOR": "Nombre del prestador",
        "VALOR_TOTAL": "VR_FACTURADO_CONCEPTO",
        "FECHA_EXPEDICION": "FECHA_PRESTACION",
        "CIUDAD_PRESTADOR": "DESCRIPCION_CIUDAD_PRESTADOR",
        "DIAGNOSTICO_PRINCIPAL": "COD_DX",
        "CUPS": "CUPS"
    }
}

SHEETS_TO_PROCESS = [
    "CONSULTA EXTERNA MEDICA",
    "HOSPITALIZACION",
    "ODONTOLOGIA",
    "URGENCIAS",
    "RAYOS X",
    "LABORATORIO",
    "TRASLADO"
]

def normalize_sheet(df, sheet_name):
    print(f"Processing sheet: {sheet_name}")
    
    # 1. Apply specific mapping if exists
    if sheet_name in MAPPINGS:
        print(f"  Applying mapping for {sheet_name}...")
        df = df.rename(columns=MAPPINGS[sheet_name])
    
    # 2. Ensure all standard headers exist
    # If a standard column is missing, add it with empty values
    for col in STANDARD_HEADERS:
        if col not in df.columns:
            # print(f"  Adding missing standard column: {col}") # Optional: verbose logging
            df[col] = None
            
    # 3. Reorder columns
    # Standard columns first (in exact order), then any extra columns found in the sheet
    current_cols = list(df.columns)
    extra_cols = [c for c in current_cols if c not in STANDARD_HEADERS]
    
    final_cols = STANDARD_HEADERS + extra_cols
    
    # Create new dataframe with ordered columns
    df_normalized = df[final_cols]
    
    return df_normalized

def main():
    print(f"Reading target file: {TARGET_FILE}")
    try:
        # Read all sheets
        xls = pd.ExcelFile(TARGET_FILE)
        all_sheets = {}
        
        with pd.ExcelWriter(OUTPUT_FILE, engine='openpyxl') as writer:
            for sheet_name in xls.sheet_names:
                if sheet_name in SHEETS_TO_PROCESS:
                    df = pd.read_excel(xls, sheet_name=sheet_name)
                    df_norm = normalize_sheet(df, sheet_name)
                    df_norm.to_excel(writer, sheet_name=sheet_name, index=False)
                    print(f"  Saved normalized sheet: {sheet_name}")
                else:
                    # Copy other sheets as is (e.g. Hoja1)
                    print(f"Copying sheet as is: {sheet_name}")
                    df = pd.read_excel(xls, sheet_name=sheet_name)
                    df.to_excel(writer, sheet_name=sheet_name, index=False)
        
        print(f"\nSUCCESS! Normalized file saved to: {OUTPUT_FILE}")
        
    except Exception as e:
        print(f"\nERROR: {e}")

if __name__ == "__main__":
    main()
