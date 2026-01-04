import pandas as pd
import os

EXCEL_PATH = "Presupuesto Oficial Diguillín (1).xlsx"
sheet_name = '1'

print(f"Probando extracción en hoja '{sheet_name}'...")

try:
    df = pd.read_excel(EXCEL_PATH, sheet_name=sheet_name, header=None)
    data_obj = {}
    
    # Imprimir algunas celdas para verificar qué ve pandas
    print(f"Celda [2,0]: '{df.iloc[2,0]}'")
    print(f"Celda [2,1]: '{df.iloc[2,1]}'")
    
    # 2. Re-implementación de la lógica para testear
    for r in range(len(df)):
        for c in range(len(df.columns)):
            val = str(df.iloc[r, c]).strip().upper()
            
            # Debugar matches
            if "PARTIDA" in val:
                print(f"DEBUG: Encontrado PARTIDA en [{r},{c}]")
            if "TOTAL NETO" in val:
                print(f"DEBUG: Encontrado TOTAL NETO en [{r},{c}]")
                if c+3 < len(df.columns):
                     for offset in range(1, 10):
                        if c+offset < len(df.columns):
                            candidate = df.iloc[r, c+offset]
                            print(f"   Candidate offset {offset}: {candidate} (Type: {type(candidate)})")

    # Lógica exacta del ETL
    for r in range(len(df)):
        for c in range(len(df.columns)):
            val = str(df.iloc[r, c]).strip().upper()
            val_next = str(df.iloc[r, c+1]).strip() if c+1 < len(df.columns) else ""
            
            if val == "PARTIDA:":
                data_obj['partida_nombre'] = val_next
            elif val == "ITEM:" and "ROL" not in str(df.iloc[r, c+2] if c+2 < len(df.columns) else ""): 
                data_obj['item_codigo'] = val_next
            elif "PRECIO UNITARIO" in val:
                    if c+1 < len(df.columns):
                        try:
                            data_obj['precio_unitario'] = float(df.iloc[r, c+1])
                        except: pass
            elif "TOTAL NETO" in val:
                    if c+3 < len(df.columns): 
                        try:
                            for offset in range(1, 10):
                                if c+offset < len(df.columns):
                                    candidate = df.iloc[r, c+offset]
                                    if isinstance(candidate, (int, float)) and candidate > 0:
                                        data_obj['total_neto'] = float(candidate)
                                        break
                        except: pass

    print("--- RESULTADO EXTRAÍDO ---")
    print(data_obj)

except Exception as e:
    print(f"Error: {e}")
