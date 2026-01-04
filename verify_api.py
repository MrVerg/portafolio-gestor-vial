import requests
import json

try:
    print("Requesting http://localhost:5001/api/roads ...")
    r = requests.get("http://localhost:5001/api/roads")
    r.raise_for_status()
    data = r.json()
    
    print("Status Code:", r.status_code)
    print("Keys in response:", list(data.keys()))
    
    if "features" in data:
        print(f"Features count: {len(data['features'])}")
        if len(data['features']) > 0:
            print("First feature properties:", data['features'][0].get('properties'))
            
            # Check for critical fields used in dashboard.js
            props = data['features'][0].get('properties', {})
            critical_fields = ['rol', 'nombre_proyecto', 'km_excel', 'total_neto', 'contratista', 'comuna']
            missing = [f for f in critical_fields if f not in props]
            if missing:
                print(f"WARNING: The following critical fields are missing in the first feature: {missing}")
            else:
                print("All critical fields present in first feature.")
    else:
        print("ERROR: 'features' key missing in response!")
        
except Exception as e:
    print(f"Error checking API: {e}")
