import pandas as pd
import json
import os
import time
from mop_api import MopAPI

# Configuración
EXCEL_PATH = os.path.join(os.path.dirname(__file__), "../Presupuesto Oficial Diguillín (1).xlsx")
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "../public/data/red_vial.geojson")
SHEET_RESUMEN = "Resumen de caminos"

def extract_excel_data():
    print("1. Leyendo archivo Excel...")
    
    # 1.a Leer Resumen para lista maestra
    df_resumen = pd.read_excel(EXCEL_PATH, sheet_name=SHEET_RESUMEN, header=1)
    # Limpieza de nombres de columnas
    df_resumen.columns = [str(c).strip() for c in df_resumen.columns]
    
    # Filtrar filas vacías o totales
    if 'ROL/ITEM' in df_resumen.columns:
        df_resumen = df_resumen[df_resumen['ROL/ITEM'].notna()]
        # Filtrar si el rol parece un total o basura
        df_resumen = df_resumen[df_resumen['ROL/ITEM'].astype(str).str.contains('N-', na=False)]
    
    caminos = []
    
    # 1.b Iterar y extraer detalles de Fichas
    # Asumimos que el N° de la hoja resumen corresponde lógicamente o intentamos matchear
    # Por simplicidad y robustez, iteraremos las filas del resumen y buscaremos datos extras
    
    print(f"   Encontrados {len(df_resumen)} caminos en el resumen.")
    
    # Cargar nombres de hojas normalizados para búsqueda robusta
    xl = pd.ExcelFile(EXCEL_PATH)
    sheet_map = {str(name).strip(): name for name in xl.sheet_names}
    print(f"   Hojas disponibles (normalizadas): {list(sheet_map.keys())[:10]}...")
    
    fichas_encontradas = 0
    
    for idx, row in df_resumen.iterrows():
        rol = str(row['ROL/ITEM']).strip()
        nombre_ref = str(row.get('DESIGNACIÓN', '')).strip()
        km_estimados = row.get('CANTIDAD (KM)', 0)
        
        camino_data = {
            "id": idx + 1,
            "rol": rol,
            "nombre_proyecto": nombre_ref,
            "km_excel": km_estimados,
            "contratista": "No asignado", # Default
            "fecha_inicio": None,
            "items_presupuesto": []
        }
        
        # Intentar leer la ficha específica
        try:
            # Obtener numero esperado y normalizar a string sin decimales ".0"
            raw_num = row.get('N° \nCAMINO', 0)
            if pd.notna(raw_num):
                num_camino = str(int(raw_num)).strip() # Elimina .0 y espacios
                
                if num_camino in sheet_map:
                    real_sheet_name = sheet_map[num_camino]
                    extract_ficha_details(real_sheet_name, camino_data)
                    fichas_encontradas += 1
        except Exception as e:
            pass 
            
        caminos.append(camino_data)
        
    print(f"   Detalles extraídos de {fichas_encontradas} fichas.")
    return caminos

def extract_ficha_details(sheet_name, data_obj):
    """Extrae datos puntuales de la hoja 'ficha' incluyendo desgloses completos"""
    try:
        df = pd.read_excel(EXCEL_PATH, sheet_name=sheet_name, header=None)
        
        # 1. Búsqueda de datos básicos
        for r in range(min(10, len(df))):
            for c in range(min(5, len(df.columns))):
                val = str(df.iloc[r, c])
                if "CONTRATISTA" in val:
                    if c+1 < len(df.columns):
                        contratista = str(df.iloc[r, c+1]).strip()
                        if contratista and contratista.lower() != 'nan':
                            data_obj['contratista'] = contratista
                            
                if "FECHA" in val:
                     if c+1 < len(df.columns):
                        fecha = str(df.iloc[r, c+1]).strip()
                        if fecha and fecha.lower() != 'nan':
                            data_obj['fecha_inicio'] = fecha
        
        # 2. Búsqueda de campos financieros básicos
        for r in range(len(df)):
            for c in range(len(df.columns)):
                val = str(df.iloc[r, c]).strip().upper()
                val_next = str(df.iloc[r, c+1]).strip() if c+1 < len(df.columns) else ""
                
                if val == "PARTIDA:":
                    data_obj['partida_nombre'] = val_next
                elif val == "ITEM:" and "ROL" not in str(df.iloc[r, c+2] if c+2 < len(df.columns) else ""): 
                    data_obj['item_codigo'] = val_next
                elif val == "UNIDAD:" and c+1 < len(df.columns):
                    data_obj['unidad'] = str(df.iloc[r, c+1]).strip()
                elif val == "CANTIDAD" and c+1 < len(df.columns):
                    try:
                        data_obj['cantidad'] = float(df.iloc[r, c+1])
                    except: pass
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
        
        # 3. Extraer tabla de MATERIALES
        materiales = []
        materiales_start = None
        for r in range(len(df)):
            cell = str(df.iloc[r, 1]).strip().upper() if len(df.columns) > 1 else ""
            if "MATERIALES" in cell and "TOTAL" not in cell:
                materiales_start = r + 1  # Saltar solo 1 fila (el encabezado de la tabla)
                break
        
        if materiales_start:
            for r in range(materiales_start, min(materiales_start + 10, len(df))):
                first_col = str(df.iloc[r, 0]).strip()
                cell_1 = str(df.iloc[r, 1]).strip().upper() if len(df.columns) > 1 else ""
                
                # Parar si encontramos marcador de fin (A, B, C) o TOTAL
                if first_col in ['A', 'B', 'C'] or 'TOTAL' in cell_1:
                    break
                
                # Saltar filas vacías
                if not first_col or first_col == 'nan':
                    continue
                
                try:
                    nombre = str(df.iloc[r, 1]).strip() if len(df.columns) > 1 else ""
                    unidad = str(df.iloc[r, 2]).strip() if len(df.columns) > 2 else ""
                    cantidad = df.iloc[r, 3] if len(df.columns) > 3 else 0
                    precio_u = df.iloc[r, 4] if len(df.columns) > 4 else 0
                    total = df.iloc[r, 5] if len(df.columns) > 5 else 0
                    
                    if nombre and nombre.lower() != 'nan' and nombre.upper() not in ['CANT.', 'P.U']:
                        materiales.append({
                            "nombre": nombre,
                            "unidad": unidad if unidad.lower() != 'nan' else '',
                            "cantidad": float(cantidad) if pd.notna(cantidad) else 0,
                            "precio_unitario": float(precio_u) if pd.notna(precio_u) else 0,
                            "total": float(total) if pd.notna(total) else 0
                        })
                except Exception as e:
                    continue
        
        data_obj['materiales'] = materiales
        
        # 4. Extraer tabla de MAQUINARIAS
        maquinarias = []
        maquinarias_start = None
        for r in range(len(df)):
            cell = str(df.iloc[r, 1]).strip().upper() if len(df.columns) > 1 else ""
            if "MAQUINARIA" in cell and "TOTAL" not in cell:
                maquinarias_start = r + 2
                break
        
        if maquinarias_start:
            for r in range(maquinarias_start, min(maquinarias_start + 15, len(df))):
                first_col = str(df.iloc[r, 0]).strip()
                if first_col in ['A', 'B', 'C', ''] or 'TOTAL' in str(df.iloc[r, 1]).upper():
                    break
                
                try:
                    nombre = str(df.iloc[r, 1]).strip() if len(df.columns) > 1 else ""
                    unidad = str(df.iloc[r, 2]).strip() if len(df.columns) > 2 else ""
                    rendimiento = df.iloc[r, 3] if len(df.columns) > 3 else 0
                    precio_u = df.iloc[r, 4] if len(df.columns) > 4 else 0
                    total = df.iloc[r, 5] if len(df.columns) > 5 else 0
                    
                    if nombre and nombre.lower() != 'nan':
                        maquinarias.append({
                            "nombre": nombre,
                            "unidad": unidad,
                            "rendimiento": float(rendimiento) if pd.notna(rendimiento) else 0,
                            "precio_unitario": float(precio_u) if pd.notna(precio_u) else 0,
                            "total": float(total) if pd.notna(total) else 0
                        })
                except:
                    continue
        
        data_obj['maquinarias'] = maquinarias
        
        # 5. Extraer tabla de MANO DE OBRA
        mano_obra = []
        mano_obra_start = None
        for r in range(len(df)):
            cell = str(df.iloc[r, 1]).strip().upper() if len(df.columns) > 1 else ""
            # Buscar encabezado de MANO DE OBRA
            if "MANO DE OBRA" in cell:
                # Verificar que no sea un total o subtotal
                if "SUB-TOTAL" not in cell and "TOTAL" not in cell:
                    mano_obra_start = r + 1  # Saltar solo 1 fila (el encabezado de la tabla)
                    break
        
        if mano_obra_start:
            for r in range(mano_obra_start, min(mano_obra_start + 10, len(df))):
                first_col = str(df.iloc[r, 0]).strip()
                cell_1 = str(df.iloc[r, 1]).strip().upper() if len(df.columns) > 1 else ""
                
                # Detectar fin de la seccion
                if 'SUB-TOTAL' in cell_1 or 'LEYES' in cell_1 or first_col in ['A', 'B', 'C']:
                    break
                
                # Saltar filas vacías o encabezados
                if not first_col or first_col == 'nan' or first_col.upper() in ['Nº', 'REND.']:
                    continue
                
                try:
                    tipo = str(df.iloc[r, 1]).strip() if len(df.columns) > 1 else ""
                    unidad = str(df.iloc[r, 2]).strip() if len(df.columns) > 2 else ""
                    rendimiento = df.iloc[r, 3] if len(df.columns) > 3 else 0
                    precio_u = df.iloc[r, 4] if len(df.columns) > 4 else 0
                    total = df.iloc[r, 5] if len(df.columns) > 5 else 0
                    
                    if tipo and tipo.lower() != 'nan' and tipo.upper() not in ['CANT.', 'REND.', 'P.U']:
                        mano_obra.append({
                            "tipo": tipo,
                            "nombre": tipo,
                            "unidad": unidad if unidad.lower() != 'nan' else 'hd',
                            "rendimiento": float(rendimiento) if pd.notna(rendimiento) else 0,
                            "cantidad": float(rendimiento) if pd.notna(rendimiento) else 0,
                            "precio_unitario": float(precio_u) if pd.notna(precio_u) else 0,
                            "total": float(total) if pd.notna(total) else 0
                        })
                except Exception as e:
                    continue
        
        data_obj['mano_obra'] = mano_obra
        
        # 6. Extraer totales y porcentajes
        for r in range(len(df)):
            for c in range(len(df.columns)):
                cell = str(df.iloc[r, c]).strip().upper()
                
                if "TOTAL MATERIALES" in cell:
                    try:
                        for offset in range(1, 8):
                            if c+offset < len(df.columns):
                                val = df.iloc[r, c+offset]
                                if isinstance(val, (int, float)) and val > 0:
                                    data_obj['total_materiales'] = float(val)
                                    break
                    except: pass
                
                elif "TOTAL MAQUINARIAS" in cell or ("TOTAL" in cell and "MAQUINARIA" in str(df.iloc[r, c-1] if c > 0 else "")):
                    try:
                        for offset in range(1, 8):
                            if c+offset < len(df.columns):
                                val = df.iloc[r, c+offset]
                                if isinstance(val, (int, float)) and val > 0:
                                    data_obj['total_maquinarias'] = float(val)
                                    break
                    except: pass
                
                elif "TOTAL MANO DE OBRA" in cell:
                    try:
                        for offset in range(1, 8):
                            if c+offset < len(df.columns):
                                val = df.iloc[r, c+offset]
                                if isinstance(val, (int, float)) and val > 0:
                                    data_obj['total_mano_obra'] = float(val)
                                    break
                    except: pass
                
                elif "GASTOS GENERALES" in cell:
                    try:
                        # Porcentaje
                        if c+1 < len(df.columns):
                            pct = df.iloc[r, c+1]
                            if isinstance(pct, (int, float)):
                                data_obj['gastos_generales_porcentaje'] = float(pct)
                        # Monto
                        if c+2 < len(df.columns):
                            monto = df.iloc[r, c+2]
                            if isinstance(monto, (int, float)) and monto > 0:
                                data_obj['gastos_generales_monto'] = float(monto)
                    except: pass
                
                elif "UTILIDADES" in cell and "GASTOS" not in cell:
                    try:
                        if c+1 < len(df.columns):
                            pct = df.iloc[r, c+1]
                            if isinstance(pct, (int, float)):
                                data_obj['utilidades_porcentaje'] = float(pct)
                        if c+2 < len(df.columns):
                            monto = df.iloc[r, c+2]
                            if isinstance(monto, (int, float)) and monto > 0:
                                data_obj['utilidades_monto'] = float(monto)
                    except: pass
                
                elif "SUB TOTAL" in cell or "SUBTOTAL" in cell:
                    try:
                        for offset in range(1, 8):
                            if c+offset < len(df.columns):
                                val = df.iloc[r, c+offset]
                                if isinstance(val, (int, float)) and val > 0:
                                    data_obj['subtotal'] = float(val)
                                    break
                    except: pass
                    
    except Exception as e:
        print(f"Error leyendo ficha {sheet_name}: {e}")

def generate_geojson(caminos):
    api = MopAPI()
    features = []
    
    print("2. Consultando geometría al MOP...")
    
    for camino in caminos:
        rol = camino['rol']
        print(f"    Procesando {rol}...", end="\r")
        
        mop_data = api.get_road_geometry(rol)
        
        geometry = None
        props = camino.copy() # Copiar datos del Excel
        
        if mop_data:
            esri_geometry = mop_data['geometry']
            
            # Conversión ESRI -> GeoJSON
            if 'paths' in esri_geometry:
                geometry = {
                    "type": "MultiLineString",
                    "coordinates": esri_geometry['paths']
                }
            
            # Enriquecer con datos oficiales
            props['mop_nombre'] = mop_data['attributes'].get('NOMBRE_CAMINO')
            props['mop_carpeta'] = mop_data['attributes'].get('CARPETA')
            props['mop_region'] = mop_data['attributes'].get('REGION')
            props['geolocated'] = True
            
            # Consultar Comuna (usando el primer punto del trazado)
            if 'paths' in esri_geometry and len(esri_geometry['paths']) > 0:
                first_path = esri_geometry['paths'][0]
                if len(first_path) > 0:
                    lon, lat = first_path[0] # [x, y]
                    comuna = api.get_comuna_by_point(lat, lon)
                    props['comuna'] = comuna
        else:
            # Si no hay geo, no podemos pintarlo en el mapa de líneas, 
            # pero podríamos ponerlo en la tabla. 
            # Para GeoJSON válido necesitamos geometría.
            # Pondremos null geometry o un punto placeholder si fuera crítico.
            # Por ahora, marcaremos como no geolocalizado
            props['geolocated'] = False
            
        feature = {
            "type": "Feature",
            "properties": props,
            "geometry": geometry
        }
        
        if geometry: # Solo agregamos al mapa si tiene geometría
            features.append(feature)
        else:
            # Opcional: Loguear missings
            pass
            
    print(f"\n   Geocodificados exitosamente: {len(features)} de {len(caminos)}")
    
    geojson = {
        "type": "FeatureCollection",
        "features": features
    }
    
    return geojson

def main():
    try:
        # 1. Extraer
        caminos = extract_excel_data()
        
        # 2. Transformar y Enriquecer
        geojson_data = generate_geojson(caminos)
        
        # 3. Cargar (Guardar)
        os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
        with open(OUTPUT_PATH, 'w', encoding='utf-8') as f:
            json.dump(geojson_data, f, ensure_ascii=False, indent=2)
            
        print(f"3. Archivo generado: {OUTPUT_PATH}")
        print("ETL Completado con éxito.")
        
    except Exception as e:
        print(f"Error fatal en ETL: {e}")

if __name__ == "__main__":
    main()
