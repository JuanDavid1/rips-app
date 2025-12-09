import pandas as pd
import os

data_dir = r"C:\laragon\www\word\data"
standard_file = os.path.join(data_dir, "BASE DE DATOS DESCUENTOS CAPRESOCA.xlsx")
target_file = os.path.join(data_dir, "ANEXO 2 RED SALUD CASANARE E.S.E. OK.xlsx")

sheets = [
    "CONSULTA EXTERNA MEDICA",
    "HOSPITALIZACION",
    "ODONTOLOGIA",
    "URGENCIAS",
    "RAYOS X",
    "LABORATORIO",
    "TRASLADO"
]

output_path = "headers_report.txt"

with open(output_path, "w", encoding="utf-8") as f:
    f.write(f"--- STANDARD FILE: {standard_file} ---\n")
    try:
        xl_std = pd.ExcelFile(standard_file)
        f.write(f"Available sheets: {xl_std.sheet_names}\n")
        
        if xl_std.sheet_names:
            first_sheet = xl_std.sheet_names[0]
            df_std = pd.read_excel(standard_file, sheet_name=first_sheet, nrows=0)
            f.write(f"Headers in '{first_sheet}':\n")
            f.write(str(list(df_std.columns)) + "\n")
    except Exception as e:
        f.write(f"Error reading standard file: {e}\n")

    f.write(f"\n--- TARGET FILE: {target_file} ---\n")
    try:
        xl_target = pd.ExcelFile(target_file)
        f.write(f"Available sheets: {xl_target.sheet_names}\n")
        
        for sheet_name in sheets:
            if sheet_name in xl_target.sheet_names:
                df_target = pd.read_excel(target_file, sheet_name=sheet_name, nrows=0)
                f.write(f"Headers in '{sheet_name}':\n")
                f.write(str(list(df_target.columns)) + "\n")
            else:
                f.write(f"Sheet '{sheet_name}' NOT FOUND in target file.\n")
    except Exception as e:
        f.write(f"Error reading target file: {e}\n")

print(f"Report written to {output_path}")
