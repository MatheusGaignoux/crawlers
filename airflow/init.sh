#!/bin/bash

PGPASSWORD=docker psql \
    -U docker airflow \
    -h postgres-airflow \
    -p 5432 \
    -c "select count(tablename) from pg_catalog.pg_tables where tableowner = 'airflow_user' and schemaname not in ('pg_catalog', 'information_schema')" > count.file

number_of_tables=$(sed -n 3p count.file | tr -d ' ')

if [ ${number_of_tables} -ge 1 ]
then {
    echo "Metastore is already defined. Passing."
}
else {
    echo "First execution. Initiating the metastore DB. Creating an admin user and a connection."
    airflow db migrate
    
    airflow users create \
    -u docker \
    -p docker \
    -f docker -l aiflow -r Admin -e docker_airflow@airflow.com
}
fi
