import requests
import os
import sys
import shutil
import json
from datetime import datetime

def download_from_zenodo():
    # Clean download dir
    if os.path.exists("download"):
        shutil.rmtree("download")
    os.makedirs("download", exist_ok=True)

    concept_doi = "10.5281/zenodo.2664077"
    print(f"Searching for latest version of dataset with Concept DOI: {concept_doi}")
    
    # Zenodo API to find records
    # Fetch more records to sort manually
    api_url = "https://zenodo.org/api/records"
    params = {
        "q": f'conceptdoi:"{concept_doi}"',
        "size": 20,
        "all_versions": "true" 
    }
    
    response = None
    try:
        response = requests.get(api_url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        hits = data.get('hits', {}).get('hits', [])
        if not hits:
            print("No records found on Zenodo.")
            sys.exit(1)
            
        print(f"Found {len(hits)} versions.")
        
        # Sort by publication date
        def get_date(hit):
            d = hit.get('metadata', {}).get('publication_date', '1900-01-01')
            return datetime.strptime(d, "%Y-%m-%d")
            
        hits.sort(key=get_date, reverse=True)
        
        latest_record = hits[0]
        record_id = latest_record.get('id')
        pub_date = latest_record.get('metadata', {}).get('publication_date')
        print(f"Selected latest record ID: {record_id} (Date: {pub_date})")
        
        files = latest_record.get('files', [])
        
        candidates = []
        for f in files:
            fname = f.get('key', f.get('filename'))
            url = f.get('links', {}).get('self', f.get('links', {}).get('download'))
            size = f.get('size', f.get('filesize', 0))
            if fname and url:
                candidates.append((fname, url, size))
        
        print("Files in record:", [c[0] for c in candidates])
        
        # Filter out metadata and readme if possible
        data_candidates = [c for c in candidates if 'metadata' not in c[0].lower() and 'readme' not in c[0].lower()]
        
        if not data_candidates:
            print("Warning: Only metadata/readme files found? Using all candidates.")
            data_candidates = candidates
            
        # Prioritize largest file
        data_candidates.sort(key=lambda x: x[2], reverse=True)
        
        if data_candidates:
            target_filename, target_url, target_size = data_candidates[0]
            print(f"Selected {target_filename} ({target_size} bytes)")
        else:
            print("No suitable file found.")
            sys.exit(1)
            
        print(f"Downloading {target_filename} from {target_url}...")
        
        r = requests.get(target_url, stream=True, timeout=120)
        r.raise_for_status()
        
        path = os.path.join("download", target_filename)
        
        with open(path, 'wb') as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"Downloaded to {path}")
        
    except Exception as e:
        print(f"Error: {e}")
        if response:
            try:
                print(response.text[:500])
            except:
                pass
        sys.exit(1)

if __name__ == "__main__":
    download_from_zenodo()
