import pandas as pd

file_path = "Presupuesto Oficial Diguillín (1).xlsx"

try:
    # Leer la hoja '1' (asumiendo que es una ficha típica)
    df = pd.read_excel(file_path, sheet_name='1', header=None)
    
    print("--- CONTENIDO HOJA '1' ---")
    # Imprimir todas las celdas no vacías para ver qué hay
    for r in range(len(df)):
        row_str = ""
        has_data = False
        for c in range(len(df.columns)):
            val = df.iloc[r, c]
            if pd.notna(val):
                row_str += f"[{r},{c}: {val}]  "
                has_data = True
        if has_data:
            print(row_str)

except Exception as e:
    print(f"Error: {e}")
