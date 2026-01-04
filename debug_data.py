import json

# Cargar GeoJSON
with open('public/data/red_vial.geojson', encoding='utf-8') as f:
    data = json.load(f)

# Revisar primera obra
props = data['features'][0]['properties']

print("=== OBRA 1 ===")
print(f"ROL: {props.get('rol')}")
print(f"\nMateriales: {len(props.get('materiales', []))} items")
if props.get('materiales'):
    print("  Ejemplo:", props['materiales'][0])
else:
    print("  VACIO!")

print(f"\nMaquinarias: {len(props.get('maquinarias', []))} items")
if props.get('maquinarias'):
    print("  Ejemplo:", props['maquinarias'][0])
else:
    print("  VACIO!")

print(f"\nMano de Obra: {len(props.get('mano_obra', []))} items")
if props.get('mano_obra'):
    print("  Ejemplo:", props['mano_obra'][0])
else:
    print("  VACIO!")

# Revisar varias obras
print("\n=== RESUMEN DE TODAS LAS OBRAS ===")
mat_count = sum(1 for f in data['features'] if f['properties'].get('materiales'))
maq_count = sum(1 for f in data['features'] if f['properties'].get('maquinarias'))
mo_count = sum(1 for f in data['features'] if f['properties'].get('mano_obra'))

print(f"Obras con materiales: {mat_count}/71")
print(f"Obras con maquinarias: {maq_count}/71")
print(f"Obras con mano de obra: {mo_count}/71")
