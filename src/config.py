# config.py
import os
import logging
from datetime import datetime



# Paths for project structure
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
CONFIG_PATH = os.path.join(PROJECT_ROOT, "src", "config", "product-crawlers.json")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, "logs")

def get_logger(market: str, brand: str, log_dir: str = LOG_DIR):
    """
    Returns a logger instance with file and console handlers, using the pattern:
    pipeline_<market>_<brand>_<yyyymmdd>.log
    """
    os.makedirs(log_dir, exist_ok=True)
    now = datetime.now()
    log_file = os.path.join(
        log_dir,
        f"pipeline_{market}_{brand}_{now.strftime('%Y%m%d')}.log"
    )
    logger = logging.getLogger(f"hermes_pipeline_{market}_{brand}")
    logger.setLevel(logging.INFO)

    # Avoid duplicate handlers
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
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    return logger
