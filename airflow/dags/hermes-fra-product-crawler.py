from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime
import subprocess
import logging

logger = logging.getLogger(__name__)

# Function to run the external Python script
def run_products_crawler(index: int = 0):
    try:
        command = ["python", "/hermes/products-crawler.py"]
        subprocess.run(command, check=True)
        logger.info(f"[{index}] products-crawler.py executed successfully.")
    except subprocess.CalledProcessError as e:
        logger.error(f"[{index}] Error while running products-crawler.py: {e}")
        raise  # Raise the exception so Airflow marks the task as failed

# Default arguments for the DAG
default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "start_date": datetime(2025, 8, 1),
}

# Define the DAG
with DAG(
    dag_id="hermes_fra_products_crawler_parallel",  # Unique DAG identifier
    default_args=default_args,
    schedule_interval=None,       # Run manually or via API trigger
    catchup=False,                # Do not backfill past dates
    tags=["hermes", "crawler", "products", "FRA"],  # Tags for UI filtering
    description="Runs multiple parallel instances of products-crawler.py",
) as dag:

    # Create 10 parallel tasks to run the crawler script
    for i in range(15):
        PythonOperator(
            task_id=f"run_products_crawler_{i}",  # Unique task ID per instance
            python_callable=run_products_crawler, # Function to execute
            op_kwargs={"index": i},               # Pass the index to the function (for logging)
        )
