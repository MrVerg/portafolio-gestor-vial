import pandas as pd

file_path = "c:/Users/sever/Desktop/WEB APPS/CONSTRU/Presupuesto Oficial Diguillín (1).xlsx"

try:
    # Read the GG sheet
    df = pd.read_excel(file_path, sheet_name='GG', header=None)
    
    # Iterate to find the structure (Item, Description, Unit, Quantity, Price, Total)
    print("--- RAW GG SHEET CONTENT (First 50 rows) ---")
    # We want to see columns that arguably contain 'Descripción' or 'Item'
    # Based on previous output, it seems unstructured or strictly formatted.
    # Let's print the first few non-null rows to understand the layout.
    
    clean_rows = []
    for index, row in df.iterrows():
        # Convert row to string but drop NaNs for readability
        r = row.dropna().tolist()
        if r:
            print(f"Row {index}: {r}")

except Exception as e:
    print(f"Error: {e}")
