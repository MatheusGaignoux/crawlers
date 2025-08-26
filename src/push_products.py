import argparse
import requests
from datetime import datetime
from zoneinfo import ZoneInfo
from config import BASE_DIR
import sys
import glob
import os

parser = argparse.ArgumentParser(description="Push products NDJSON to remote API, parametrized by source.")
parser.add_argument("--source", required=True, help="Source name (used to find the NDJSON file and set import_id)")
args = parser.parse_args()

source = args.source
paris_time = datetime.now(ZoneInfo("Europe/Paris"))
import_id_time = int(paris_time.timestamp() * 1000)

# Only keep the first part of source (before any underscore) and lowercase for import_id
import_id_source = source.split('_')[0].lower()

# Find the latest JSONL file for the given source
exports_dir = os.path.join(BASE_DIR, "exports")
pattern_jsonl = os.path.join(exports_dir, f"{source}*.jsonl")
files = glob.glob(pattern_jsonl)
if not files:
    print(f"No JSONL file found for source '{source}' in {exports_dir}")
    sys.exit(1)
latest_file = max(files, key=os.path.getmtime)

token_file_path = f"{BASE_DIR}/config/token"
import_id = f"{import_id_time}_{import_id_source}"

# Read the token from file
try:
    with open(token_file_path, "r", encoding="utf-8") as f:
        token = f.read().strip()
except Exception as e:
    print(f"Error reading token file: {e}")
    sys.exit(1)

# Define URL and headers
url = f"https://crackshell.luxurynsight.com/crawled/save/{import_id}"
headers = {
    "X-Token": token
}

# Open the latest NDJSON/JSONL file and send the POST request
try:
    with open(latest_file, "rb") as file:
        file_name = os.path.basename(latest_file)
        files = {
            "productsFile": (file_name, file, "application/json")
        }
        response = requests.post(url, headers=headers, files=files)
except Exception as e:
    print(f"Error reading NDJSON/JSONL file: {e}")
    sys.exit(1)

# Print response status
print(f"Status Code: {response.status_code}")
print("Response Text:", response.text)
