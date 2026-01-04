from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
import os
import shutil
from datetime import datetime

import sys
import logging

# Configurar logging para capturar errores de inicio en archivo
log_file = os.path.join(os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(__file__), 'boot_debug.log')
logging.basicConfig(filename=log_file, level=logging.DEBUG, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

try:
    logging.info("Iniciando servidor...")
    
    # Detectar modo de ejecución (Script o Exe congelado)
    if getattr(sys, 'frozen', False):
        logging.info("Modo: FROZEN (Ejecutable)")
        # Modo EXE: Recursos internos en sys._MEIPASS
        BASE_DIR = os.path.dirname(sys.executable)
        INTERNAL_STATIC = os.path.join(sys._MEIPASS, 'public')
        # Archivo de datos persistente junto al ejecutable
        DATA_FILE = os.path.join(BASE_DIR, 'red_vial.geojson')
    else:
        logging.info("Modo: DEV (Script Python)")
        # Modo Desarrollo
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        INTERNAL_STATIC = os.path.abspath(os.path.join(BASE_DIR, '../public'))
        DATA_FILE = os.path.join(INTERNAL_STATIC, 'data', 'red_vial.geojson')
    
    logging.info(f"INTERNAL_STATIC: {INTERNAL_STATIC}")
    logging.info(f"DATA_FILE: {DATA_FILE}")

    if not os.path.exists(INTERNAL_STATIC):
        logging.error(f"CRITICAL: Static folder not found at {INTERNAL_STATIC}")

    app = Flask(__name__, static_folder=INTERNAL_STATIC, static_url_path='')
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
    CORS(app)
except Exception as e:
    logging.critical(f"Error fatal al iniciar: {e}", exc_info=True)
    raise e

# Utilidad para leer/escribir
def read_data():
    # En modo EXE, si no existe el archivo externo, intentar copiar el default desde el bundle
    if getattr(sys, 'frozen', False) and not os.path.exists(DATA_FILE):
        bundled_data = os.path.join(INTERNAL_STATIC, 'data', 'red_vial.geojson')
        if os.path.exists(bundled_data):
            try:
                print(f"Inicializando datos desde: {bundled_data}")
                shutil.copy(bundled_data, DATA_FILE)
            except Exception as e:
                print(f"Error copiando datos iniciales: {e}")

    if not os.path.exists(DATA_FILE):
        return {"type": "FeatureCollection", "features": []}
    
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_data(data):
    # En modo EXE, esto guarda en la misma carpeta del exe
    try:
        shutil.copy(DATA_FILE, DATA_FILE + ".bak")
    except:
        pass # Puede fallar si no existe backup previo o permisos
        
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.route('/')
def serve_index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/dashboard.html')
def serve_dashboard():
    return send_from_directory(app.static_folder, 'dashboard.html')

# --- API ENDPOINTS ---

@app.route('/api/roads', methods=['GET'])
def get_roads():
    data = read_data()
    return jsonify(data)

# Import MopAPI - add scripts directory to path for both dev and frozen modes
scripts_dir = os.path.join(BASE_DIR if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__)), '../scripts' if not getattr(sys, 'frozen', False) else 'scripts')
scripts_dir = os.path.abspath(scripts_dir)
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)
    
from mop_api import MopAPI

@app.route('/api/roads', methods=['POST'])
def add_road():
    """Crear nueva obra (Feature) con consulta al MOP"""
    new_props = request.json
    data = read_data()
    
    # Generar ID simple
    max_id = 0
    for f in data['features']:
        fid = f['properties'].get('id', 0)
        if isinstance(fid, int) and fid > max_id:
            max_id = fid
            
    new_id = max_id + 1
    rol_input = new_props.get('rol', 'S/N')
    
    # Estructura base
    new_feature = {
        "type": "Feature",
        "properties": {
            "id": new_id,
            "rol": rol_input,
            "nombre_proyecto": new_props.get('nombre_proyecto', 'Nueva Obra'),
            "km_excel": float(new_props.get('km_excel', 0)),
            "contratista": new_props.get('contratista', ''),
            "fecha_inicio": new_props.get('fecha_inicio', None),
            # Defaults
            "geolocated": False,
            "comuna": "Por definir"
        },
        "geometry": None
    }
    
    # --- CONSULTA MOP ---
    if rol_input and rol_input != 'S/N':
        try:
            print(f"Consultando MOP para rol: {rol_input}")
            api = MopAPI()
            mop_data = api.get_road_geometry(rol_input)
            
            if mop_data:
                # 1. Geometría
                esri_geometry = mop_data.get('geometry', {})
                if 'paths' in esri_geometry:
                    new_feature['geometry'] = {
                        "type": "MultiLineString",
                        "coordinates": esri_geometry['paths']
                    }
                    new_feature['properties']['geolocated'] = True
                    
                    # 2. Comuna (usando primer punto)
                    if len(esri_geometry['paths']) > 0 and len(esri_geometry['paths'][0]) > 0:
                        lon, lat = esri_geometry['paths'][0][0]
                        comuna = api.get_comuna_by_point(lat, lon)
                        if comuna:
                            new_feature['properties']['comuna'] = comuna
                            
                # 3. Datos Atributos Oficiales
                attrs = mop_data.get('attributes', {})
                new_feature['properties']['mop_nombre'] = attrs.get('NOMBRE_CAMINO')
                new_feature['properties']['mop_carpeta'] = attrs.get('CARPETA')
                new_feature['properties']['mop_region'] = attrs.get('REGION')
                
                # Si el usuario no puso nombre, usar el oficial
                if new_feature['properties']['nombre_proyecto'] == 'Nueva Obra':
                     new_feature['properties']['nombre_proyecto'] = attrs.get('NOMBRE_CAMINO')
                     
        except Exception as e:
            print(f"Error consultando MOP en POST: {e}")
            
    data['features'].append(new_feature)
    save_data(data)
    
    return jsonify(new_feature), 201

@app.route('/api/roads/<int:road_id>', methods=['PUT'])
def update_road(road_id):
    """Editar propiedades de una obra"""
    updates = request.json
    data = read_data()
    
    found = False
    updated_feature = None
    
    for f in data['features']:
        if f['properties'].get('id') == road_id:
            # Actualizar solo campos permitidos (Editable fields)
            # El usuario pidió editar información de obra, no la externa.
            # Sin embargo, el endpoint recibe lo que mande el front.
            # Aquí actualizamos propiedades clave.
            p = f['properties']
            p['rol'] = updates.get('rol', p.get('rol'))
            p['nombre_proyecto'] = updates.get('nombre_proyecto', p.get('nombre_proyecto'))
            p['km_excel'] = updates.get('km_excel', p.get('km_excel'))
            p['contratista'] = updates.get('contratista', p.get('contratista'))
            p['fecha_inicio'] = updates.get('fecha_inicio', p.get('fecha_inicio'))
            
            found = True
            updated_feature = f
            break
            
    if not found:
        return jsonify({"error": "Road not found"}), 404
        
    save_data(data)
    return jsonify(updated_feature)


@app.route('/api/roads/<int:road_id>', methods=['DELETE'])
def delete_road(road_id):
    data = read_data()
    initial_len = len(data['features'])
    
    data['features'] = [f for f in data['features'] if f['properties'].get('id') != road_id]
    
    if len(data['features']) == initial_len:
        return jsonify({"error": "Road not found"}), 404
        
    save_data(data)
    return jsonify({"success": True})

if __name__ == '__main__':
    try:
        logging.info("Iniciando Flask app en puerto 5001...")
        print("Iniciando servidor REST en http://localhost:5001")
        
        # Abrir navegador automáticamente solo en modo EXE
        if getattr(sys, 'frozen', False):
            import webbrowser
            import threading
            def open_browser():
                import time
                time.sleep(1.5)  # Esperar a que el servidor inicie
                webbrowser.open('http://localhost:5001')
            threading.Thread(target=open_browser, daemon=True).start()
            logging.info("Browser auto-launch programado")
        
        app.run(host='0.0.0.0', port=5001, debug=False)
    except Exception as e:
        logging.critical(f"Error fatal en app.run: {e}", exc_info=True)
        import traceback
        with open(os.path.join(BASE_DIR, 'crash_log.txt'), 'w') as f:
            f.write(f"CRASH: {e}\n\n")
            f.write(traceback.format_exc())
        raise

