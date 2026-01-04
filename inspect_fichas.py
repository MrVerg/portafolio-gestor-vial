import pandas as pd

file_path = "Presupuesto Oficial Diguillín (1).xlsx"
target_sheets = ['1', '10', '20'] # Muestreo de hojas numéricas

try:
    for sheet in target_sheets:
        print(f"\n--- Inspeccionando Ficha (Hoja {sheet}) ---")
        # Leemos todo como string para evitar problemas de tipos mixtos iniciales
        df = pd.read_excel(file_path, sheet_name=sheet, header=None)
        
        # Mostramos una vista de cuadrícula para entender las coordenadas de los datos
        print(f"Dimensiones: {df.shape}")
        
        # Estrategia: Buscar celdas clave y ver sus valores adyacentes
        keywords = ['OBRA:', 'CAMINO:', 'ROL', 'CONTRATISTA:', 'FECHA:', 'CANTIDAD']
        
        found_data = {}
        for r_idx, row in df.iterrows():
            for c_idx, value in enumerate(row):
                str_val = str(value).strip() if pd.notna(value) else ""
                
                # Chequear si alguna keyword está en esta celda
                for key in keywords:
                    if key in str_val:
                        # Intentar obtener el valor de la celda a la derecha o abajo
                        # A la derecha (misma fila, col + 1)
                        val_right = df.iloc[r_idx, c_idx + 1] if c_idx + 1 < df.shape[1] else "N/A"
                        # Abajo (fila + 1, misma col) - A veces los formatos ponen el label arriba
                        val_down = df.iloc[r_idx + 1, c_idx] if r_idx + 1 < df.shape[0] else "N/A"
                        
                        print(f"Encontrado '{key}' en [{r_idx},{c_idx}].")
                        print(f"  -> Derecha: {val_right}")
                        print(f"  -> Abajo:   {val_down}")

except Exception as e:
    print(f"Error al analizar fichas: {e}")
