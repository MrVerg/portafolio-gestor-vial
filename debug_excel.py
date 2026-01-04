import pandas as pd

# Leer hoja 1 del Excel
df = pd.read_excel('Presupuesto Oficial Diguillín (1).xlsx', sheet_name='1', header=None)

print("=== BUSCANDO SECCIONES ===\n")

# Buscar MATERIALES
print("MATERIALES:")
for r in range(len(df)):
    for c in range(min(6, len(df.columns))):
        cell = str(df.iloc[r, c]).upper()
        if "MATERIAL" in cell:
            print(f"  [{r},{c}]: {df.iloc[r, c]}")

print("\nMAQUINARIAS:")
for r in range(len(df)):
    for c in range(min(6, len(df.columns))):
        cell = str(df.iloc[r, c]).upper()
        if "MAQUINARIA" in cell:
            print(f"  [{r},{c}]: {df.iloc[r, c]}")

print("\nMANO DE OBRA:")
for r in range(len(df)):
    for c in range(min(6, len(df.columns))):
        cell = str(df.iloc[r, c]).upper()
        if "MANO DE OBRA" in cell:
            print(f"  [{r},{c}]: {df.iloc[r, c]}")

print("\n=== CONTENIDO ALREDEDOR DE MATERIALES ===")
# Mostrar filas 8-13 (donde debería estar materiales)
for r in range(8, 14):
    row_data = []
    for c in range(6):
        val = df.iloc[r, c]
        if pd.notna(val):
            row_data.append(f"[{c}]={val}")
    if row_data:
        print(f"Fila {r}: {' | '.join(row_data)}")

print("\n=== CONTENIDO ALREDEDOR DE MANO DE OBRA ===")
# Mostrar filas 22-28
for r in range(22, 29):
    row_data = []
    for c in range(6):
        val = df.iloc[r, c]
        if pd.notna(val):
            row_data.append(f"[{c}]={val}")
    if row_data:
        print(f"Fila {r}: {' | '.join(row_data)}")
