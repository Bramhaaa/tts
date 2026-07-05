import os
import urllib.request
from dataset_pipeline.config import RAW_DIR
from dataset_pipeline.dataset_registry import DATASET_REGISTRY

def download_file(url: str, dest_path: str):
    """
    Downloads file from URL supporting basic checks to avoid re-downloading.
    """
    if os.path.exists(dest_path):
        print(f"File already exists: {dest_path}. Skipping download.")
        return True
        
    print(f"Downloading {url} to {dest_path}...")
    try:
        # User-agent header to prevent requests from getting blocked
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        with urllib.request.urlopen(req) as response, open(dest_path, 'wb') as out_file:
            out_file.write(response.read())
        print("Download completed successfully.")
        return True
    except Exception as e:
        print(f"Failed to download {url}: {str(e)}")
        if os.path.exists(dest_path):
            os.remove(dest_path)
        return False

def run_download_pipeline():
    print("=== Starting Dataset Download Pipeline ===")
    
    for name, info in DATASET_REGISTRY.items():
        print(f"\nProcessing dataset: {name}")
        
        if info["type"] == "automatic":
            for url in info["download_urls"]:
                filename = url.split("/")[-1]
                dest_path = os.path.join(RAW_DIR, filename)
                download_file(url, dest_path)
        else:
            print(f"[MANUAL STEP REQUIRED] for {name}:")
            print(f"  Source: {info['source']}")
            print(f"  Description: {info['description']}")
            print("  Please download files manually and place them in the directory:")
            print(f"    {RAW_DIR}")
            
    print("\n=== Download Pipeline Finished ===")

if __name__ == "__main__":
    run_download_pipeline()
