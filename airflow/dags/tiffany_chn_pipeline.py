import subprocess
import logging
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.utils.dates import days_ago
from datetime import datetime

logger = logging.getLogger(__name__)

PYTHON_EXECUTABLE = "python"
CATALOG_SCRIPT = "/src/pipelines/tiffany_catalog.py"
PRODUCTS_SCRIPT = "/src/pipelines/tiffany_products.py"

# Function to run catalog crawler
def run_catalog_crawler(market: str, category: str):
    command = [
        PYTHON_EXECUTABLE,
        CATALOG_SCRIPT,
        "--market", market,
        "--category", category,
        "--method", "requests"
    ]
    subprocess.run(command, check=True)

# Function to run products crawler
def run_products_crawler(index: int = 0):
    try:
        command = [PYTHON_EXECUTABLE, PRODUCTS_SCRIPT, "--market", "CHN", "--method", "requests"]
        subprocess.run(command, check=True)
        logger.info(f"[{index}] tiffany_products.py executed successfully.")
    except subprocess.CalledProcessError as e:
        logger.error(f"[{index}] Error while running tiffany_products.py: {e}")
        raise

# Export MongoDB step
def export_mongo():
    command = [
        PYTHON_EXECUTABLE,
        "/src/export_mongo_to_jsonl.py",
        "--source", "Tiffany_CHN"
    ]
    subprocess.run(command, check=True)

export_task = PythonOperator(
    task_id="export_mongo_to_jsonl",
    python_callable=export_mongo
)

def run_tiffany_offsets(category: str):
    command = [
        PYTHON_EXECUTABLE,
        "/src/pipelines/tiffany_offsets.py",
        "--market", "CHN",
        "--category", category,
        "--per_page", "12"
    ]
    subprocess.run(command, check=True)

export_task = PythonOperator(
    task_id="export_mongo_to_jsonl",
    python_callable=export_mongo
)

default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "start_date": days_ago(1),
    "email_on_failure": False,
    "email_on_retry": False,
}

with DAG(
    dag_id="tiffany_chn_full_crawler_pipeline",
    default_args=default_args,
    description="Run catalog and product crawlers in sequence, each in parallel for CHN",
    schedule_interval=None,
    catchup=False,
    tags=["tiffany", "crawler", "catalog", "products", "CHN"]
) as dag:

    # Parallel catalog-crawler tasks
    categories = [
        "JEWELRY",
        "ENGAGEMENT_RINGS",
        "WEDDING_BANDS_SETS",
        "COUPLES_RINGS"
    ]
    catalog_tasks = []
    for category in categories:
        generate_offsets_task = PythonOperator(
            task_id=f"generate_offsets_{category.lower()}",
            python_callable=run_tiffany_offsets,
            op_kwargs={
               "category": category,
            },
        )

        catalog_task = PythonOperator(
            task_id=f"run_catalog_crawler_{category.lower()}",
            python_callable=run_catalog_crawler,
            op_kwargs={"market": "CHN", "category": category},
        )

        generate_offsets_task >> catalog_task
        catalog_tasks.append(catalog_task)

    dummy_task = DummyOperator(task_id="catalog_to_product_transition")
    pre_export_dummy = DummyOperator(task_id="pre_export_dummy")

    products_tasks = []
    for i in range(15):
        task = PythonOperator(
            task_id=f"run_products_crawler_{i}",
            python_callable=run_products_crawler,
            op_kwargs={"index": i},
        )
        products_tasks.append(task)

    for catalog_task in catalog_tasks:
        catalog_task >> dummy_task
    dummy_task >> products_tasks
    for pt in products_tasks:
        pt >> pre_export_dummy
    pre_export_dummy >> export_task
