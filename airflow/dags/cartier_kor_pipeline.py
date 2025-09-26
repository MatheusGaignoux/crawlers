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
CATALOG_SCRIPT = "/src/pipelines/cartier_catalog.py"
PRODUCTS_SCRIPT = "/src/pipelines/cartier_products.py"

def run_cartier_offsets(category: str):
    command = [
        PYTHON_EXECUTABLE,
        "/src/pipelines/cartier_offsets.py",
        "--market", "KOR",
        "--category", category,
        "--method", "zenrows"
    ]
    subprocess.run(command, check=True)

# Function to run catalog crawler
def run_catalog_crawler(market: str, category: str):
    command = [
        PYTHON_EXECUTABLE,
        CATALOG_SCRIPT,
        "--market", market,
        "--category", category,
        "--method", "zenrows"
    ]
    subprocess.run(command, check=True)

# Function to run products crawler
def run_products_crawler(index: int = 0):
    try:
        command = [PYTHON_EXECUTABLE, PRODUCTS_SCRIPT, "--market", "KOR"]
        subprocess.run(command, check=True)
        logger.info(f"[{index}] cartier_products.py executed successfully.")
    except subprocess.CalledProcessError as e:
        logger.error(f"[{index}] Error while running cartier_products.py: {e}")
        raise

# Export MongoDB step
def export_mongo():
    command = [
        PYTHON_EXECUTABLE,
        "/src/export_mongo_to_jsonl.py",
        "--source", "Cartier_KOR"
    ]
    subprocess.run(command, check=True)

export_task = PythonOperator(
    task_id="export_mongo_to_jsonl",
    python_callable=export_mongo
)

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
    dag_id="cartier_kor_full_crawler_pipeline",
    default_args=default_args,
    description="Run catalog and product crawlers in sequence, each in parallel",
    schedule_interval=None,
    catchup=False,
    tags=["cartier", "crawler", "catalog", "products", "KOR"]
) as dag:

    # Parallel catalog-crawler tasks
    categories = ["JEWELRY", "HIGH_JEWELRY"]
    catalog_tasks = []
    for category in categories:
        generate_offsets_task = PythonOperator(
            task_id=f"generate_offsets_{category.lower()}",
            python_callable=run_cartier_offsets,
            op_kwargs={
               "category": category,
            },
        )

        catalog_task = PythonOperator(
            task_id=f"run_catalog_crawler_{category.lower()}",
            python_callable=run_catalog_crawler,
            op_kwargs={"market": "KOR", "category": category},
        )

        generate_offsets_task >> catalog_task
        catalog_tasks.append(catalog_task)

    # Task dummy para conectar as duas partes
    dummy_task = DummyOperator(task_id="catalog_to_product_transition")

    # Dummy task to synchronize before export
    pre_export_dummy = DummyOperator(task_id="pre_export_dummy")

    # Parallel products-crawler tasks (15)
    products_tasks = []
    for i in range(15):
        task = PythonOperator(
            task_id=f"run_products_crawler_{i}",
            python_callable=run_products_crawler,
            op_kwargs={"index": i},
        )
        products_tasks.append(task)

    # Task connections:
    # 1. All catalog-crawler tasks -> dummy_task
    for catalog_task in catalog_tasks:
        catalog_task >> dummy_task
    
    # 2. Dummy Task -> all products-crawler tasks
    dummy_task >> products_tasks

    # 3. All products_tasks -> pre_export_dummy
    for pt in products_tasks:
        pt >> pre_export_dummy

    # 4. pre_export_dummy -> export_task
    pre_export_dummy >> export_task
