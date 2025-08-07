import os
import json
import argparse
import time
import re

from tinydb import TinyDB
from config import JSON_FILE, BASE_DIR, logger

def fix_double_encoded_utf8(text: str) -> str:
    try:
        return text.encode('latin1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text

def sanitize_name(name: str) -> str:
    # Remove invisible/control characters
    return re.sub(r'[\x00-\x1F\x7F\u200B-\u200D\uFEFF]', '', name).strip()

def normalize_skus(skus: list[str]) -> list[str]:
    updated_skus = []
    seen = set()

    for sku in skus:
        if ' ' in sku:
            sku_v = sku.replace(' ', 'v')
            if sku_v not in seen:
                updated_skus.append(sku_v)
                seen.add(sku_v)
        if sku not in seen:
            updated_skus.append(sku)
            seen.add(sku)
    return updated_skus

def update_product_fields(product: dict) -> dict:
    # Fix double-encoded UTF-8
    product = {
        k: fix_double_encoded_utf8(v) if isinstance(v, str) else v
        for k, v in product.items()
    }

    # Clean name
    if "name" in product and isinstance(product["name"], str):
        product["name"] = sanitize_name(product["name"])

    # Normalize SKUs
    if "skus" in product and isinstance(product["skus"], list):
        product["skus"] = normalize_skus(product["skus"])

    # Normalize source
    if "source" in product and isinstance(product["source"], str):
        parts = product["source"].split("_", 1)
        if parts:
            product["source"] = parts[0].capitalize() + ("_" + parts[1] if len(parts) > 1 else "")

    # Add Object_Id
    if "source" in product and "skus" in product and product["skus"]:
        product["objectID"] = f"{product['source']}_{product['skus'][0]}"

    # Fix previewUrl
    if "previewUrl" in product and isinstance(product["previewUrl"], str):
        if product["previewUrl"].startswith("//"):
            product["previewUrl"] = "https:" + product["previewUrl"]

    # Low case in raw categories
    if "categories" in product and isinstance(product["categories"], list):
        product["categories"] = [x.lower() for x in product["categories"]]

    return product


def export_products_to_ndjson(output_path: str = None) -> None:
    start_time = time.time()

    db = TinyDB(JSON_FILE)
    products_table = db.table("products")
    products = products_table.all()

    if output_path is None:
        export_dir = os.path.join(BASE_DIR, "exports")
        os.makedirs(export_dir, exist_ok=True)
        output_path = os.path.join(export_dir, "products.ndjson")

    logger.info(f"Exporting {len(products)} products to NDJSON at '{output_path}'.")

    with open(output_path, "w", encoding="utf-8") as f:
        for product in products:
            cleaned_product = update_product_fields(product)
            f.write(json.dumps(cleaned_product, ensure_ascii=False) + "\n")

    elapsed = round(time.time() - start_time, 2)
    logger.info(f"Export complete. {len(products)} records written. Time elapsed: {elapsed} seconds.")

if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description="Export TinyDB products table to NDJSON.")
        parser.add_argument("--output", help="Path to output .ndjson file")
        args = parser.parse_args()

        export_products_to_ndjson(args.output)
    except KeyboardInterrupt:
        logger.warning("Export interrupted by user.")
    except Exception as e:
        logger.exception(f"Unexpected error during NDJSON export: {e}")
