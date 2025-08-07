from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import subprocess
import logging

# Set up logging
logger = logging.getLogger("airflow")

# Task 1: Run the catalog crawler script
def run_catalog_crawler():
    try:
        command = ["python", "/hermes/catalog-crawler.py", "--market", "FRA"]
        subprocess.run(command, check=True)
        logger.info("catalog-crawler.py executed successfully.")
    except subprocess.CalledProcessError as e:
        logger.error(f"Error while running catalog-crawler.py: {e}")
        raise

# Task 2: Run the products crawler script
def run_products_crawler():
    try:
        command = ["python", "/hermes/products-crawler.py"]
        subprocess.run(command, check=True)
        logger.info("products-crawler.py executed successfully.")
    except subprocess.CalledProcessError as e:
        logger.error(f"Error while running products-crawler.py: {e}")
        raise

# Default DAG arguments
default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "start_date": datetime(2025, 8, 1),
    #"retries": 1,
    #"retry_delay": timedelta(minutes=5),
}

# Define the DAG
with DAG(
    dag_id="hermes_fra_pipeline",
    default_args=default_args,
    schedule_interval=None,  # Run manually or set cron if needed
    catchup=False,
    tags=["hermes", "pipeline", "FRA"],
    description="Runs Hermes FRA catalog crawler, then products crawler sequentially.",
) as dag:

    # First task: catalog
    run_catalog = PythonOperator(
        task_id="run_catalog_crawler",
        python_callable=run_catalog_crawler,
    )

    # Second task: products
    run_products = PythonOperator(
        task_id="run_products_crawler",
        python_callable=run_products_crawler,
    )

    # Set execution order
    run_catalog >> run_products
