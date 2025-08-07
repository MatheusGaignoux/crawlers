# Crawlers Project

This repository contains a set of crawlers and data pipelines for extracting, processing, and exporting product catalog data. The project leverages Airflow for workflow orchestration and includes custom Python scripts for crawling, extraction, and loading of data.

## Structure
- **airflow/**: Airflow configuration, DAGs, and initialization scripts.
- **hermes/**: Python scripts for crawling, extracting, loading, and exporting product data. Includes configuration files and a prototype notebook.
- **docker/**: Dockerfile for Airflow setup.
- **postgresql-airflow/**: PostgreSQL data and configuration for Airflow metadata storage.

## Getting Started
1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Start services:**
   Use Docker Compose to start Airflow and PostgreSQL:
   ```bash
   docker-compose up
   ```
3. **Configure Airflow:**
   - Edit `airflow/config/airflow.cfg` and `airflow/config/webserver_config.py` as needed.
   - Place your DAGs in `airflow/dags/`.

## Usage
- Run crawlers and pipelines via Airflow web UI or CLI.
- You can also run crawler scripts directly from the terminal. For example:
  ```bash
  python hermes/catalog-crawler.py --help
  python hermes/products-crawler.py

The main flags available for the crawler scripts are:
- `--market <market>`: Specify the market to crawl (e.g., FRA, USA).
- `--category <category>`: Specify the product category to crawl.

Example usage:
```bash
python hermes/catalog-crawler.py --market FRA --category bags
```
  ```
- Exported data can be found in `hermes/exports/`.
- Logs are stored in `hermes/logs/`.

## Privacy Statement
This project may collect usage data for monitoring and improvement purposes. Please read our privacy statement and learn how to opt out.

## License
Specify your license here.
