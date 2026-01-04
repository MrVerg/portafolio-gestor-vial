import requests
import urllib.parse
import time

class MopAPI:
    BASE_URL = "https://rest-sit.mop.gob.cl/arcgis/rest/services/VIALIDAD/Red_Vial_Chile/MapServer/3/query"
    
    def __init__(self):
        self.session = requests.Session()
    
    def get_road_geometry(self, rol):
        """
        Busca un camino por su ROL y retorna su geometría y atributos oficiales.
        Retorna None si no se encuentra.
        """
        # Limpieza básica del rol para asegurar formato correcto
        rol_clean = rol.strip()
        
        # Parámetros de la consulta ArcGIS
        params = {
            'where': f"ROL='{rol_clean}'",
            'outFields': 'NOMBRE_CAMINO,ROL,CARPETA,CLASIFICACION,REGION,KM_TRAMO',
            'returnGeometry': 'true',
            'outSR': '4326', # WGS84 para compatibilidad web (Leaflet)
            'f': 'json'
        }
        
        try:
            # Codificar URL correctamente
            query_string = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
            url = f"{self.BASE_URL}?{query_string}"
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if 'features' in data and len(data['features']) > 0:
                # Retornamos el primer match
                return data['features'][0]
            else:
                # Intentar búsqueda difusa si la exacta falla
                # A veces los roles tienen espacios o formatos distintos
                print(f"   [INFO] No encontrado exacto '{rol_clean}', intentando búsqueda flexible...")
                return self._retry_fuzzy_search(rol_clean)
                
        except Exception as e:
            print(f"   [ERROR] Fallo al consultar MOP para {rol}: {e}")
            return None

    def get_comuna_by_point(self, lat, lon):
        """Consulta la capa de DPA para saber la comuna de un punto (lat, lon)"""
        url = "https://rest-sit.mop.gob.cl/arcgis/rest/services/INTEROP/SERVICIO_DPA/MapServer/1/query"
        params = {
            'geometry': f"{lon},{lat}", # x,y
            'geometryType': 'esriGeometryPoint',
            'inSR': '4326',
            'spatialRel': 'esriSpatialRelIntersects',
            'outFields': 'COMUNA',
            'returnGeometry': 'false',
            'f': 'json'
        }
        
        try:
            response = self.session.get(url, params=params, timeout=5)
            data = response.json()
            if 'features' in data and len(data['features']) > 0:
                return data['features'][0]['attributes'].get('COMUNA')
        except:
            pass
        return None

    def _retry_fuzzy_search(self, rol):
        """Intento de búsqueda con LIKE para casos difíciles"""
        try:
            params = {
                'where': f"ROL LIKE '%{rol}%'",
                'outFields': 'NOMBRE_CAMINO,ROL,CARPETA,CLASIFICACION',
                'returnGeometry': 'true',
                'outSR': '4326',
                'f': 'json'
            }
            
            response = self.session.get(self.BASE_URL, params=params, timeout=10)
            data = response.json()
            
            if 'features' in data and len(data['features']) > 0:
                print(f"   [SUCCESS] Encontrado con búsqueda flexible: {data['features'][0]['attributes']['ROL']}")
                return data['features'][0]
            
            return None
        except:
            return None
