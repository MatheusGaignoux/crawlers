# config.py

import os
import logging
from datetime import datetime

# Current timestamp
NOW = datetime.now()

# Base directory (folder where this file is located)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Output paths
OUTPUT_DIR = os.path.join(BASE_DIR, "db")
LOG_DIR = os.path.join(BASE_DIR, "logs")

# Ensure output folders exist
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# File paths
DB_FILE = os.path.join(OUTPUT_DIR, f"hermes_crawler_{NOW.strftime('%Y%m')}.db")
JSON_FILE = os.path.join(OUTPUT_DIR, f"hermes_crawler_{NOW.strftime('%Y%m')}.json")
OFFSETS_TRACK_JSON_FILE = os.path.join(OUTPUT_DIR, f"hermes_offsets_crawler_{NOW.strftime('%Y%m')}.json")

# Log filename with current date
LOG_FILE = os.path.join(LOG_DIR, f"pipeline_{NOW.strftime('%Y%m%d')}.log")

# Logger setup
logger = logging.getLogger("hermes_pipeline")
logger.setLevel(logging.INFO)

if not logger.handlers:
    formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s]: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console output
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File output
    file_handler = logging.FileHandler(LOG_FILE)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
