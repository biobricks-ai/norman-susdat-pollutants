import pandas as pd
import os
import glob
import zipfile
import shutil
import numpy as np

def build_brick():
    download_dir = "download"
    files = glob.glob(os.path.join(download_dir, "*"))
    if not files:
        raise FileNotFoundError("No files found in download directory")
    
    file_path = files[0] # Assume one file
    print(f"Processing {file_path}")
    
    # Handle ZIP
    if file_path.endswith(".zip"):
        print("Unzipping...")
        with zipfile.ZipFile(file_path, 'r') as zip_ref:
            zip_ref.extractall(download_dir)
        files = [f for f in glob.glob(os.path.join(download_dir, "*")) if f != file_path and not f.endswith("__MACOSX")]
        data_files = [f for f in files if f.endswith(".xlsx") or f.endswith(".csv")]
        if not data_files:
             raise FileNotFoundError("No data file extracted from zip")
        file_path = data_files[0]
        print(f"Found extracted file: {file_path}")

    # Read Data
    if file_path.endswith(".xlsx"):
        df = pd.read_excel(file_path)
    elif file_path.endswith(".csv"):
        # SusDat csv might use semicolon
        try:
            df = pd.read_csv(file_path, low_memory=False)
            if len(df.columns) < 2:
                 df = pd.read_csv(file_path, sep=';', low_memory=False)
        except:
            df = pd.read_csv(file_path, sep=';', low_memory=False)
    else:
        raise ValueError(f"Unknown file format: {file_path}")

    # Clean column names
    df.columns = [str(c).strip().replace(" ", "_").replace("-", "_").replace("[", "").replace("]", "").replace("+", "plus").replace("/", "_per_").lower() for c in df.columns]
    
    # Handle duplicate columns
    if len(df.columns) != len(set(df.columns)):
        print("Warning: Duplicate columns found. Deduping...")
        new_cols = []
        seen = {}
        for c in df.columns:
            if c not in seen:
                seen[c] = 1
                new_cols.append(c)
            else:
                seen[c] += 1
                new_cols.append(f"{c}_{seen[c]}")
        df.columns = new_cols

    print("Columns:", df.columns.tolist())
    
    # Rename critical columns
    rename_map = {
        'norman_susdat_id': 'norman_id',
        'name': 'compound_name',
        'stdinchi': 'inchi',
        'stdinchikey': 'inchikey',
        'monoiso_mass': 'monoisotopic_mass',
        'molecular_formula': 'formula',
        'exp_logkow_episuite': 'logkow_experimental',
        'logkow_episuite': 'logkow_predicted',
        'mplushplus': 'm_plus_h',
        'm_h_': 'm_minus_h'
    }
    
    # Fuzzy match for rename
    for col in df.columns:
        if col in rename_map:
            continue # Exact match
        # Manual overrides
        if 'smiles' in col and 'ms_ready' not in col and 'dashboard' not in col:
             # Prefer 'smiles' if exists, otherwise rename first found
             if 'smiles' not in rename_map:
                 rename_map[col] = 'smiles'
    
    df.rename(columns=rename_map, inplace=True)
    
    # Ensure SMILES
    if 'smiles' not in df.columns:
        print("Warning: SMILES column not found.")
    
    # Convert numeric columns
    # Identify potential numeric columns by name or content
    numeric_keywords = ['mass', 'weight', 'toxicity', 'lc50', 'ec50', 'logkow', 'rti', 'm_plus', 'm_minus']
    
    for col in df.columns:
        if any(k in col for k in numeric_keywords):
            # Try to convert to numeric
            print(f"Converting {col} to numeric...")
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Drop rows where critical info is missing? No, keep all.
    # But drop rows where everything is null
    df.dropna(how='all', inplace=True)
    
    # Convert object columns to string explicitly to please Arrow
    for col in df.columns:
        if df[col].dtype == 'object':
            df[col] = df[col].astype(str).replace('nan', None)

    # Save to parquet
    os.makedirs("brick", exist_ok=True)
    output_path = "brick/data.parquet"
    df.to_parquet(output_path, index=False)
    print(f"Saved to {output_path}. Records: {len(df)}")

if __name__ == "__main__":
    build_brick()
