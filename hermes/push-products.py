import requests
from datetime import datetime
from zoneinfo import ZoneInfo
from config import BASE_DIR

paris_time = datetime.now(ZoneInfo("Europe/Paris"))
import_id_time = int(paris_time.timestamp() * 1000)

# Define paths
crawl_output_save_path = f"{BASE_DIR}/exports/Hermes_FRA_20250903.ndjson"
token_file_path = f"{BASE_DIR}/config/token"
import_id = f"{import_id_time}_hermes"  # Substitua ou defina dinamicamente se necessário

# Read the token from file
with open(token_file_path, "r", encoding="utf-8") as f:
    token = f.read().strip()

# Define URL and headers
url = f"https://crackshell.luxurynsight.com/crawled/save/{import_id}"
headers = {
    "X-Token": token
}

# Open the NDJSON file and send the POST request
with open(crawl_output_save_path, "rb") as file:
    files = {
        "productsFile": ("Hermes_FRA_20250903.ndjson", file, "application/json")
    }
    response = requests.post(url, headers=headers, files=files)

# Print response status
print(f"Status Code: {response.status_code}")
print("Response Text:", response.text)
