import subprocess
import logging
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.utils.dates import days_ago
from airflow.utils.helpers import chain
from datetime import datetime

# Setup logger
logger = logging.getLogger(__name__)

# Paths
PYTHON_EXECUTABLE = "python"
CATALOG_SCRIPT = "/hermes/catalog-crawler.py"
PRODUCTS_SCRIPT = "/hermes/products-crawler.py"

# Function to run catalog crawler
def run_catalog_crawler(market: str, category: str):
    command = [
        PYTHON_EXECUTABLE,
        CATALOG_SCRIPT,
        "--market", market,
        "--category", category,
    ]
    subprocess.run(command, check=True)

# Function to run products crawler
def run_products_crawler(index: int = 0):
    try:
        command = [PYTHON_EXECUTABLE, PRODUCTS_SCRIPT]
        subprocess.run(command, check=True)
        logger.info(f"[{index}] products-crawler.py executed successfully.")
    except subprocess.CalledProcessError as e:
        logger.error(f"[{index}] Error while running products-crawler.py: {e}")
        raise

# DAG default args
default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "start_date": days_ago(1),
    "email_on_failure": False,
    "email_on_retry": False,
}

# Define the DAG
with DAG(
    dag_id="hermes_fra_full_crawler_pipeline",
    default_args=default_args,
    description="Run catalog and product crawlers in sequence, each in parallel",
    schedule_interval=None,
    catchup=False,
    tags=["hermes", "crawler", "catalog", "products", "FRA"]
) as dag:

    # Parallel catalog-crawler tasks
    categories = ["BIJOUTERIEARGENT", "BIJOUTERIEOR", "MENJEWELRY", "WOMENJEWELRYALL"]
    catalog_tasks = []
    for category in categories:
        task = PythonOperator(
            task_id=f"run_catalog_crawler_{category.lower()}",
            python_callable=run_catalog_crawler,
            op_kwargs={"market": "FRA", "category": category},
        )
        catalog_tasks.append(task)

    # Task dummy para conectar as duas partes
    dummy_task = DummyOperator(task_id="catalog_to_product_transition")

    # Parallel products-crawler tasks (15)
    products_tasks = []
    for i in range(15):
        task = PythonOperator(
            task_id=f"run_products_crawler_{i}",
            python_callable=run_products_crawler,
            op_kwargs={"index": i},
        )
        products_tasks.append(task)

    # Conectando as tarefas:
    # 1. Todas as tarefas do catalog-crawler -> dummy_task
    for catalog_task in catalog_tasks:
        catalog_task >> dummy_task
    
    # 2. Dummy Task -> todas as tarefas do products-crawler
    dummy_task >> products_tasks
