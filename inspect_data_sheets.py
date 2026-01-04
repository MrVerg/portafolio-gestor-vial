import pandas as pd

file_path = "Presupuesto Oficial Diguillín (1).xlsx"
target_sheets = ['Datos', 'Resumen de caminos', 'PPTO Oficial']

try:
    for sheet in target_sheets:
        print(f"\n--- Inspeccionando hoja: {sheet} ---")
        try:
            # Leemos sin encabezado primero para ver dónde empiezan los datos
            df = pd.read_excel(file_path, sheet_name=sheet, header=None, nrows=15)
            print(df.to_json(orient='records', indent=2))
        except Exception as e:
            print(f"No se pudo leer la hoja {sheet}: {e}")
            
except Exception as e:
    print(f"Error general: {e}")
