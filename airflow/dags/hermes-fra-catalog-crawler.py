from airflow import DAG
from airflow.operators.python_operator import PythonOperator
from airflow.utils.dates import days_ago
from datetime import datetime, timedelta
import subprocess

# Path to python executable and script in the container
python_executable = "python"
script_path = "/hermes/catalog-crawler.py"

def run_catalog_crawler(market: str, category: str):
    command = [
        python_executable,
        script_path,
        "--market",
        market,
        "--category",
        category,
    ]
    subprocess.run(command, check=True)

default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    #"retries": 1,
}

with DAG(
    "hermes_fra_catalog_crawler_parallel",
    default_args=default_args,
    description="Run catalog-crawler.py for FRA market categories in parallel",
    schedule_interval=None,  
    start_date=days_ago(1),
    catchup=False,
    tags=["hermes", "crawler", "catalog", "FRA"]
) as dag:

    categories = ["BIJOUTERIEARGENT", "BIJOUTERIEOR", "MENJEWELRY", "WOMENJEWELRYALL"]

    for category in categories:
        PythonOperator(
            task_id=f"run_catalog_crawler_{category.lower()}",
            python_callable=run_catalog_crawler,
            op_kwargs={"market": "FRA", "category": category},
        )
