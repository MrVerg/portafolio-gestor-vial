import pandas as pd
import json
import os

EXCEL_PATH = "Presupuesto Oficial Diguillín (1).xlsx"
OUTPUT_PATH = "public/data/gg_data.json"

def extract_gg():
    print("Iniciando extracción de hoja GG...")
    data = {"items": [], "totals": {}}
    
    try:
        df = pd.read_excel(EXCEL_PATH, sheet_name='GG', header=None)
        
        start_reading = False
        
        for index, row in df.iterrows():
            # Convert row to list of strings/vals
            r = [str(x).strip() if pd.notna(x) else "" for x in row.tolist()]
            
            # Simple parser logic: assuming columns match visual layout
            # Col 0: Item ID (e.g. 1.1)
            # Col 1: Description
            # Col 2: Unit
            # Col 3: Qty
            # Col 4: Price
            # Col 5: Total
            
            # Check for header/start
            if "ITEM" in r[0] or "DESCRIPCION" in r[1]:
                start_reading = True
                continue
                
            # Check for Total Footer
            if "VALOR TOTAL" in r[1] or "VALOR TOTAL" in r[0]:
                label = r[1] if r[1] else r[0]
                # Find the first numeric value after label
                value = next((x for x in row.tolist() if isinstance(x, (int, float))), 0)
                data["totals"][label] = value
                continue
            
            if "TOTAL OFERTA" in r[0] or "TOTAL OFERTA" in r[1]:
                value = next((x for x in row.tolist() if isinstance(x, (int, float))), 0)
                data["totals"]["TOTAL OFERTA"] = value
                break

            if start_reading:
                # Validate it's a data row (has Item or Description)
                item_code = r[0]
                desc = r[1]
                
                # Skip subheaders or empty rows
                if not item_code and not desc: 
                    continue
                
                # Skip "Subtotal" lines if they don't look like main lines (optional)
                
                # Extract numeric values carefully
                try:
                    qty = float(r[3]) if r[3] else 0
                    price = float(r[4]) if r[4] else 0
                    total = float(r[5]) if r[5] else 0
                except:
                    qty, price, total = 0,0,0
                    
                entry = {
                    "item": item_code,
                    "description": desc,
                    "unit": r[2],
                    "qty": qty,
                    "price": price,
                    "total": total
                }
                
                # Only add if it has a description or a valid code
                if desc or item_code:
                    data["items"].append(entry)

        # Save to JSON
        # Helper to avoid NaN in JSON
        def sanitize(obj):
            if isinstance(obj, float) and (obj != obj or obj == float('inf') or obj == float('-inf')):
                return 0
            if isinstance(obj, dict):
                return {k: sanitize(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [sanitize(v) for v in obj]
            return obj

        sanitized_data = sanitize(data)

        os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
        with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
            json.dump(sanitized_data, f, indent=4, ensure_ascii=False)
            
        print(f"Extracción exitosa. Guardado en {OUTPUT_PATH}")
        print(f"Items encontrados: {len(data['items'])}")
        
    except Exception as e:
        print(f"Error extrayendo GG: {e}")

if __name__ == "__main__":
    extract_gg()
