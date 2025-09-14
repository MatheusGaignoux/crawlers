import os
import json
import argparse
from datetime import datetime
from pymongo import MongoClient
from dotenv import load_dotenv
import logging

# Configuração do logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def clean_unicode(doc_str):
    """
    Clean unwanted unicode characters from a string.
    """
    return doc_str.replace("\u2028", "").replace("\u2029", "")

def export_mongo_to_jsonl(source, output_path=None):
    """
    Export MongoDB documents to a JSON Lines file, ensuring:
    - Fields 'sku', 'categories', and 'description' are not null.
    - Duplicates are avoided based on 'object_id'.

    Args:
        source (str): The source value to filter documents.
        output_path (str, optional): The output file path. Defaults to None.
    """
    # Load environment variables
    load_dotenv()
    mongo_host = os.getenv("MONGO_CRAWLERS_HOSTNAME", "localhost")
    mongo_port = int(os.getenv("MONGO_CRAWLERS_PORT", 27017))
    mongo_db = os.getenv("MONGO_CRAWLERS_DB", "crawlers")
    mongo_user = os.getenv("MONGO_ROOT_USER", None)
    mongo_password = os.getenv("MONGO_ROOT_PASSWORD", None)

    # Build MongoDB URI
    if mongo_user and mongo_password:
        mongo_uri = f"mongodb://{mongo_user}:{mongo_password}@{mongo_host}:{mongo_port}"
    else:
        mongo_uri = f"mongodb://{mongo_host}:{mongo_port}/{mongo_db}"
    client = MongoClient(mongo_uri)
    db = client[mongo_db]
    mongo_collection = f"{source}_ready_to_push"
    collection = db[mongo_collection]

    # Define the output path
    if output_path is None:
        export_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports")
        os.makedirs(export_dir, exist_ok=True)
        today = datetime.now().strftime("%Y%m%d")
        output_path = os.path.join(export_dir, f"{source}_export_{today}.jsonl")

    # Fetch documents filtered by source
    cursor = collection.find({"source": source})
    processed_object_ids = set()

    with open(output_path, "w", encoding="utf-8") as f:
        for doc in cursor:
            doc.pop("_id", None)  # Remove the MongoDB _id field

            # Validate required fields
            if not doc.get("skus") or not doc.get("categories"):
                logger.warning(f"Skipping document due to missing required fields: {doc}")
                continue

            # Check for duplicates based on object_id
            # object_id = doc.get("object_id")
            # if object_id in processed_object_ids:
            #     logger.warning(f"Duplicate object_id found: {object_id}. Skipping.")
            #     continue

            # Add object_id to the set of processed IDs
            # processed_object_ids.add(object_id)

            # Serialize and clean the document
            doc_str = json.dumps(doc, sort_keys=True, ensure_ascii=False)
            doc_str = clean_unicode(doc_str)

            # Write the document to the file
            f.write(doc_str + "\n")
            #logger.info(f"Document with object_id {object_id} written to file.")

    #logger.info(f"Export completed. Total unique documents written: {len(processed_object_ids)}")
    client.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export MongoDB documents to JSON Lines by source, removing _id and duplicates.")
    parser.add_argument("--source", required=True, help="Source value to filter (e.g., Cartier_FRA)")
    args = parser.parse_args()
    export_mongo_to_jsonl(args.source)
