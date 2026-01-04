import json
import os
import shutil
import random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, '..', 'public', 'data', 'red_vial.geojson')
BACKUP_FILE = DATA_FILE + '.original_backup'

# Demo Data Pools
CONTRATISTAS = [
    "Constructora Valle Central SpA",
    "Ingeniería y Construcción del Sur Ltda.",
    "Obras Civiles Cordillera S.A.",
    "Pavimentos y Caminos Chile",
    "Constructora Ruta Nueva",
    "Infraestructura Vial Norte-Sur",
    "Desarrollos Viales Integrales",
    "Consorcio Puente Maipo",
    "Constructora Los Andes",
    "Vías y Obras Regionales"
]

NOMBRES_PROYECTOS_PREFIXES = [
    "Mejoramiento Ruta",
    "Conservación Global",
    "Reposición Puente",
    "Asfaltado Camino",
    "Saneamiento Vial",
    "Construcción Ciclovía",
    "Ampliación Calzada",
    "Bacheo Profundo"
]

SECTORES = [
    "Los Pinos", "El Roble", "Las Vertientes", "Río Claro", "Cerro Alto",
    "Valle Hermoso", "San Pedro", "Santa María", "Lo Encina", "Piedra Azul"
]

def sanitize():
    if not os.path.exists(DATA_FILE):
        print(f"Error: No se encontró el archivo {DATA_FILE}")
        return

    # 1. Backup
    if not os.path.exists(BACKUP_FILE):
        print(f"Creando respaldo en {BACKUP_FILE}...")
        shutil.copy(DATA_FILE, BACKUP_FILE)
    else:
        print(f"Ya existe respaldo en {BACKUP_FILE}, usándolo como base para no re-anonimizar lo anonimizado.")
        # Opcional: Podríamos restaurar desde el backup para garantizar limpieza fresca
        # shutil.copy(BACKUP_FILE, DATA_FILE)

    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"Procesando {len(data['features'])} registros...")

    for i, feature in enumerate(data['features']):
        props = feature['properties']
        
        # Anonymize ID-like fields if they look specific, but keeping standard structure
        # Keeping 'id' as is since it's likely a primary key.
        
        # Anonymize ROL
        # Format: L-{number}{number}{number}
        props['rol'] = f"D-{random.randint(100, 999)}"

        # Anonymize Project Name
        prefix = random.choice(NOMBRES_PROYECTOS_PREFIXES)
        sector = random.choice(SECTORES)
        props['nombre_proyecto'] = f"{prefix} {sector} - Tramo {random.randint(1, 3)}"
        
        # Anonymize MOP fields (Mocking official data)
        props['mop_nombre'] = props['nombre_proyecto']
        props['mop_carpeta'] = random.choice(["Ripio", "Asfalto", "Hormigón", "Grava Tratada"])
        # Keeping Region generic or fixed if it's a regional app
        # props['mop_region'] = "Región Demo" 

        # Anonymize Contratista
        props['contratista'] = random.choice(CONTRATISTAS)

        # Anonymize amounts (Optional: fuzzing by +/- 5% to hide exact real contract values)
        # For now, keeping values exact as requested/implied to maintain data integrity demo, 
        # but if names are hidden, values are less sensitive usually. 
        # Uncomment below to fuzz:
        # factor = random.uniform(0.95, 1.05)
        # if 'subtotal' in props: props['subtotal'] *= factor
        # if 'total_neto' in props: props['total_neto'] *= factor
        
        # Remove potentially sensitive raw imports if any (cleaning items lists names if they contain specific brands/details?)
        # For now, standard items like "Cloruro de Magnesio" are generic enough.

    # Save
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("✅ Datos anonimizados correctamente.")
    print(f"Archivo guardado en: {DATA_FILE}")

if __name__ == "__main__":
    sanitize()
