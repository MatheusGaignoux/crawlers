import os
import psycopg2
import hashlib
import json
import pandas as pd
import random
from typing import List, Dict

from pymongo import MongoClient

def get_mongo_client():
    """Get a MongoDB client using environment variables."""
    #mongo_host = os.getenv("MONGO_CRAWLERS_HOSTNAME", "localhost")
    mongo_host = "mongodb"
    mongo_port = int(os.getenv("MONGO_CRAWLERS_PORT", 27017))
    mongo_db = os.getenv("MONGO_CRAWLERS_DB", "crawlers")
    mongo_user = os.getenv("MONGO_ROOT_USER", None)
    mongo_password = os.getenv("MONGO_ROOT_PASSWORD", None)

    if mongo_user and mongo_password:
        mongo_uri = f"mongodb://{mongo_user}:{mongo_password}@{mongo_host}:{mongo_port}"
    else:
        mongo_uri = f"mongodb://{mongo_host}:{mongo_port}/{mongo_db}"
    return MongoClient(mongo_uri)

def get_db_connection():
    """Get a database connection using environment variables."""
    db_user = os.getenv("CRAWLER_DB_USER")
    db_password = os.getenv("CRAWLER_DB_PASSWORD")
    db_name = "crawlers"  # os.getenv("CRAWLER_DB_NAME")
    db_host = "postgresql-crawlers"  # os.getenv("CRAWLER_DB_HOST")
    db_port = os.getenv("CRAWLER_DB_PORT")

    return psycopg2.connect(
        dbname=db_name,
        user=db_user,
        password=db_password,
        host=db_host,
        port=db_port
    )

def insert_into_extract_list(product_list: List[Dict], market_source: Dict) -> None:
    """Insert a list of products into the extract_list table in PostgreSQL, ignoring duplicates."""
    conn = get_db_connection()
    cursor = conn.cursor()

    for product in product_list:
        id = hashlib.md5((product["url"]+product["sku"]).encode('utf-8')).hexdigest()  # Generate a unique ID based on the URL
        url = product["url"]
        preview_url = product["previewUrl"]
        sku = product["sku"]
        # skus = product["skus"]
        name = product["name"]
        price = product["price"]
        extras = json.dumps(product["extras"]) if product.get("extras") else "{}"
        market = market_source.get("market")
        currency = market_source.get("currency")
        source = market_source.get("source")
        cursor.execute("""
            INSERT INTO extract_list (
                id,
                sku,
                -- skus,
                name,
                url,
                preview_url,
                price,
                extras,
                market,
                currency,
                source,
                extracted
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            ON CONFLICT (id) DO NOTHING;
        """, (
            id,
            sku,
            # skus,
            name,
            url,
            preview_url,
            price,
            extras,
            market,
            currency,
            source,
            False  # extracted
        ))

    conn.commit()
    cursor.close()
    conn.close()

def get_non_extracted(source, limit: int = 100) -> List[Dict[str, str]]:
    """Fetch a shuffled list of SKUs not yet extracted or in progress."""

    boolean_fields = [
        "extracted", "in_progress"
    ]

    conn = get_db_connection()
    query = f"""
        SELECT *
        FROM extract_list
        WHERE source = '{source}'
            AND extracted = FALSE
    """
    df = pd.read_sql(query, conn)
    conn.close()

    for field in boolean_fields:
        if field in df.columns:
            df[field] = df[field].apply(lambda x: bool(x) if pd.notna(x) else None)

    records = df.to_dict(orient="records")
    random.shuffle(records)
    return records[:limit]

def mark_in_progress(source, id: str) -> bool:
    """Mark a product as in progress in the extract_list table."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE extract_list
        SET in_progress = TRUE
        WHERE id = %s AND source = %s AND extracted = FALSE AND (in_progress IS NULL OR in_progress = FALSE)
    """, (id, source))
    conn.commit()
    updated_rows = cursor.rowcount
    cursor.close()
    conn.close()

    return updated_rows > 0

def clear_in_progress(source, id: str) -> None:
    """Clear the in_progress status for a product in the extract_list table."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE extract_list
        SET in_progress = FALSE
        WHERE id = %s AND source = %s
    """, (id, source))
    conn.commit()
    cursor.close()
    conn.close()

def update_extracted(source, id: str) -> None:
    """Update the extracted status for a product in the extract_list table."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE extract_list
        SET extracted = TRUE    
        WHERE id = %s AND source = %s
    """, (id, source))
    conn.commit()
    cursor.close()
    conn.close()

def insert_document(source: str, document: Dict, logger) -> None:
    """Insert a document into the MongoDB collection using environment variables from .env."""
    # Do not insert if name, sku, or url are None or empty
    if not document.get("name") or not document.get("skus") or not document.get("url"):
        logger.warning(f"Document is missing required fields: {document}")
        return
    mongo_db = os.getenv("MONGO_CRAWLERS_DB", "crawlers")
    client = get_mongo_client()
    db = client[mongo_db]
    collection = db[f"{source}_ready_to_push"]
    if "_id" in document:
        collection.update_one({"_id": document["_id"]}, {"$set": document}, upsert=True)
    else:
        collection.insert_one(document)
    client.close()
    logger.info(f"Product {document.get('skus')[0]} extracted and saved.")

if __name__ == "__main__":
    pass
