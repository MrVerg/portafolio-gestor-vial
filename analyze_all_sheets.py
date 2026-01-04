import pandas as pd
import json

file_path = "Presupuesto Oficial Diguillín (1).xlsx"

try:
    xl = pd.ExcelFile(file_path)
    print(f"Total de hojas: {len(xl.sheet_names)}\n")
    
    analysis = {}
    
    for sheet_name in xl.sheet_names:
        print(f"\n{'='*80}")
        print(f"HOJA: {sheet_name}")
        print('='*80)
        
        try:
            df = pd.read_excel(file_path, sheet_name=sheet_name, header=None, nrows=50)
            
            # Información básica
            print(f"Dimensiones: {df.shape[0]} filas x {df.shape[1]} columnas")
            
            # Buscar etiquetas clave en las primeras 50 filas
            keywords = ['TOTAL', 'PRECIO', 'CANTIDAD', 'UNIDAD', 'ITEM', 'PARTIDA', 
                       'MATERIAL', 'MAQUINARIA', 'MANO DE OBRA', 'CONTRATISTA', 
                       'FECHA', 'ROL', 'CAMINO', 'OBRA', 'PRESUPUESTO', 'COSTO',
                       'GASTOS', 'UTILIDAD', 'NETO', 'IVA', 'BRUTO']
            
            found_keywords = {}
            for r in range(min(50, len(df))):
                for c in range(len(df.columns)):
                    cell_val = str(df.iloc[r, c]).upper()
                    for kw in keywords:
                        if kw in cell_val:
                            if kw not in found_keywords:
                                found_keywords[kw] = []
                            found_keywords[kw].append(f"[{r},{c}]: {df.iloc[r, c]}")
            
            if found_keywords:
                print("\nPalabras clave encontradas:")
                for kw, locations in sorted(found_keywords.items()):
                    print(f"  {kw}: {len(locations)} ocurrencias")
                    # Mostrar primeras 3
                    for loc in locations[:3]:
                        print(f"    {loc}")
            
            # Mostrar primeras 10 filas con datos
            print("\nPrimeras filas con contenido:")
            rows_shown = 0
            for r in range(min(20, len(df))):
                row_data = []
                has_data = False
                for c in range(min(10, len(df.columns))):
                    val = df.iloc[r, c]
                    if pd.notna(val):
                        row_data.append(f"[{c}]={val}")
                        has_data = True
                if has_data and rows_shown < 10:
                    print(f"  Fila {r}: {' | '.join(row_data[:5])}")
                    rows_shown += 1
                    
        except Exception as e:
            print(f"Error leyendo hoja: {e}")
    
    print("\n" + "="*80)
    print("ANÁLISIS COMPLETADO")
    print("="*80)

except Exception as e:
    print(f"Error: {e}")
