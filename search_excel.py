import pandas as pd

file_path = "Presupuesto Oficial Diguillín (1).xlsx"

def search_in_excel(keyword):
    print(f"Buscando '{keyword}' en el archivo...")
    try:
        xl = pd.ExcelFile(file_path)
        for sheet in xl.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet, header=None)
            # Convertir todo a string
            mask = df.apply(lambda x: x.astype(str).str.contains(keyword, case=False, na=False))
            
            if mask.any().any():
                print(f"\n--- Encontrado en Hoja: {sheet} ---")
                # Mostrar coordenadas donde aparece
                for r in range(len(df)):
                    for c in range(len(df.columns)):
                        if str(df.iloc[r, c]).lower().find(keyword.lower()) != -1:
                            val = str(df.iloc[r, c])
                            print(f"  [{r}, {c}]: {val[:100]}...") # Mostrar extracto
                            
                            # Mostrar contexto (celdas vecinas)
                            if c+1 < len(df.columns):
                                print(f"      -> Derecha: {df.iloc[r, c+1]}")
                                
    except Exception as e:
        print(f"Error: {e}")

search_in_excel("Comuna")
