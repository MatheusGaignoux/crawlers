FROM python:3.12

ARG AIRFLOW_VERSION=2.10.2
ENV AIRFLOW_HOME=/airflow

# Create airflow directories
RUN mkdir -p ${AIRFLOW_HOME}/dags

# Copy airflow config and init script
COPY airflow/config ${AIRFLOW_HOME}
COPY airflow/init.sh ${AIRFLOW_HOME}/init.sh
RUN chmod +x ${AIRFLOW_HOME}/init.sh

# Install required OS packages (OpenJDK 11, postgresql client, build tools)
RUN apt-get update -y && \
    apt-get install -y --no-install-recommends \
        default-jdk \
        postgresql-client \
        curl \
        build-essential \
        libpq-dev && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Install Apache Airflow with PostgreSQL support (pin to python 3.12 constraints)
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-3.12.txt"\
    --break-system-packages && \
    pip install "apache-airflow[postgres]" --break-system-packages

# For web scraping and browser automation, install Chrome and dependencies
RUN apt-get update && apt-get install -y chromium \
    && apt-get clean && rm -rf /var/lib/apt/lists/* && \
    apt-get update -y && apt install -y chromium-driver

# Copy requirements.txt and install additional Python packages
COPY requirements.txt ${AIRFLOW_HOME}/requirements.txt

WORKDIR ${AIRFLOW_HOME}

# Install requirements directly (avoid venv inside container)
RUN pip install --no-cache-dir -r requirements.txt

# Expose Airflow webserver port
EXPOSE 8080

# Run the initialization script as entrypoint
CMD /airflow/init.sh
