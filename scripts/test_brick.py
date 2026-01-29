import pandas as pd
import os
import json

def verify():
    print("Verifying brick...")
    if not os.path.exists("brick/data.parquet"):
        print("Error: brick/data.parquet missing")
        exit(1)
        
    df = pd.read_parquet("brick/data.parquet")
    print(f"Rows: {len(df)}")
    print(f"Columns: {len(df.columns)}")
    
    if len(df) < 1000:
        print("Error: Too few rows")
        exit(1)
        
    # Check for required columns from datapackage
    with open(".bb/datapackage.json") as f:
        dp = json.load(f)
        
    schema_cols = [c['name'] for c in dp['tables'][0]['tableSchema']['columns']]
    missing = [c for c in schema_cols if c not in df.columns]
    
    if missing:
        print(f"Error: Missing columns from schema: {missing}")
        exit(1)
        
    print("Verification passed.")

if __name__ == "__main__":
    verify()
