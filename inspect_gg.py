import pandas as pd
import json

file_path = "c:/Users/sever/Desktop/WEB APPS/CONSTRU/Presupuesto Oficial Diguillín (1).xlsx"

try:
    # Read the GG sheet (assuming it exists, otherwise list sheets)
    xls = pd.ExcelFile(file_path)
    if 'GG' in xls.sheet_names:
        df = pd.read_excel(file_path, sheet_name='GG', header=None, nrows=20)
        print("SHEET: GG")
        print(df.to_string())
    else:
        print(f"Sheet 'GG' not found. Available sheets: {xls.sheet_names}")
        # Try to guess similar name
        for sheet in xls.sheet_names:
            if 'GASTOS' in sheet.upper() or 'GENERAL' in sheet.upper():
                print(f"Reading potential sheet: {sheet}")
                df = pd.read_excel(file_path, sheet_name=sheet, header=None, nrows=20)
                print(df.to_string())
except Exception as e:
    print(f"Error: {e}")
