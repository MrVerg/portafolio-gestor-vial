import requests
import json

url = "https://rest-sit.mop.gob.cl/arcgis/rest/services/INTEROP/SERVICIO_DPA/MapServer/1/query"

# Coordenada de prueba (N-437)
params = {
    'geometry': '-72.045014,-36.557597',
    'geometryType': 'esriGeometryPoint',
    'inSR': '4326',
    'spatialRel': 'esriSpatialRelIntersects',
    'outFields': 'COMUNA,PROVINCIA',
    'returnGeometry': 'false',
    'f': 'json'
}

try:
    print(f"Consultando servicio: {url}")
    response = requests.get(url, params=params, timeout=10)
    data = response.json()
    print(json.dumps(data, indent=2))
except Exception as e:
    print(f"Error: {e}")
