import pandas as pd
import json

file_path = "Presupuesto Oficial Diguillín (1).xlsx"

try:
    # Leer las primeras filas para entender la estructura
    # Usamos None para leer todas las hojas
    xl = pd.ExcelFile(file_path)
    sheets = xl.sheet_names
    print(f"Hojas encontradas: {sheets}")
    
    for sheet in sheets:
        print(f"\n--- Estructura de la hoja: {sheet} ---")
        df = pd.read_excel(file_path, sheet_name=sheet, nrows=10)
        print(f"Columnas: {df.columns.tolist()}")
        print("Primeras 5 filas:")
        print(df.head(5).to_json(orient='records', indent=2))
        print("\n" + "="*50)

except Exception as e:
    print(f"Error al leer el archivo: {e}")
