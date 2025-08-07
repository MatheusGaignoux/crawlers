import pandas as pd
import json
import random
import re
from sqlite3 import connect
from tinydb import TinyDB, where
from typing import Dict, List, Tuple
from tinydb.storages import JSONStorage

from config import DB_FILE, JSON_FILE, OFFSETS_TRACK_JSON_FILE

def create_hermes_extract_list() -> None:
    """Create SQLite table to track SKU extraction, with unique SKUs and full product metadata."""
    conn = connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS hermes_extract_list (
            sku TEXT UNIQUE NOT NULL,
            url TEXT NOT NULL,
            previewUrl TEXT,
            price NUMERIC,
            productCode TEXT,
            moreColors BOOLEAN,
            size TEXT,
            avgColor TEXT,
            isColorless BOOLEAN,
            departmentCode TEXT,
            familyCode TEXT,
            divisionCode TEXT,
            priceType TEXT,
            slug TEXT,
            secondId TEXT,
            personalize BOOLEAN,
            "stock.ecom" BOOLEAN,
            "stock.retail" BOOLEAN,
            "stock.hasVariantInEcomStock" BOOLEAN,
            "stock.displayOnly" BOOLEAN,
            market TEXT,
            currency TEXT,
            source TEXT,
            extracted BOOLEAN NOT NULL,
            in_progress BOOLEAN DEFAULT FALSE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME
        )
    """)
    conn.commit()
    conn.close()

def insert_into_extract_list(base_path: str, product_list: List[Dict], market_source: Dict) -> None:
    """Insert a list of products into the extract list table, ignoring duplicates."""
    conn = connect(DB_FILE)
    cursor = conn.cursor()

    for product in product_list:
        url = base_path + product["url"]
        # match = re.search(r"-([A-Z0-9]+[a-zA-Z]?[0-9]+)/?$", url)
        # if match:
        #     sku = match.group(1)
        # else:
        #     sku = product["sku"].replace(" ", "v")
        sku = product["sku"]
        preview_url = next((asset["url"] for asset in product["assets"] if asset.get("type") == "image" and asset.get("position") == 1), None)
        price = product.get("price")
        product_code = product.get("productCode")
        more_colors = product.get("moreColors")
        size = product.get("size")
        avg_color = product.get("avgColor")
        is_colorless = product.get("isColorless")
        department_code = product.get("departmentCode")
        family_code = product.get("familyCode")
        division_code = product.get("divisionCode")
        price_type = product.get("priceType")
        slug = product.get("slug")
        second_id = product.get("secondId")
        personalize = product.get("personalize")
        stock_ecom = product.get("stock", {}).get("ecom")
        stock_retail = product.get("stock", {}).get("retail")
        has_variant_in_ecom_stock = product.get("stock", {}).get("hasVariantInEcomStock")
        display_only = product.get("stock", {}).get("displayOnly")
        market = market_source.get("market")
        currency = market_source.get("currency")
        source = market_source.get("source")
        cursor.execute("""
            INSERT OR IGNORE INTO hermes_extract_list (
                sku,
                url,
                previewUrl,
                price,
                productCode,
                moreColors,
                size,
                avgColor,
                isColorless,
                departmentCode,
                familyCode,
                divisionCode,
                priceType,
                slug,
                secondId,
                personalize,
                "stock.ecom",
                "stock.retail",
                "stock.hasVariantInEcomStock",
                "stock.displayOnly",
                market,
                currency,
                source,
                extracted
            ) VALUES (
                ?,  -- sku
                ?,  -- url
                ?,  -- previewUrl
                ?,  -- price
                ?,  -- productCode
                ?,  -- moreColors
                ?,  -- size
                ?,  -- avgColor
                ?,  -- isColorless
                ?,  -- departmentCode
                ?,  -- familyCode
                ?,  -- divisionCode
                ?,  -- priceType
                ?,  -- slug
                ?,  -- secondId
                ?,  -- personalize
                ?,  -- "stock.ecom"
                ?,  -- "stock.retail"
                ?,  -- "stock.hasVariantInEcomStock"
                ?,  -- "stock.displayOnly"
                ?,  -- market,
                ?,  -- currency
                ?,  -- source
                ?   -- extracted
            )
        """, (
            sku,
            url,
            preview_url,
            price,
            product_code,
            more_colors,
            size,
            avg_color,
            is_colorless,
            department_code,
            family_code,
            division_code,
            price_type,
            slug,
            second_id,
            personalize,
            stock_ecom,
            stock_retail,
            has_variant_in_ecom_stock,
            display_only,
            market,
            currency,
            source,
            False  # extracted
        ))

    conn.commit()
    conn.close()

def get_non_extracted(limit: int = 200) -> List[Dict[str, str]]:
    """Fetch a shuffled list of SKUs not yet extracted or in progress."""
    boolean_fields = [
        "moreColors", "isColorless", "personalize",
        "stock.ecom", "stock.retail", 
        "stock.hasVariantInEcomStock", "stock.displayOnly",
        "extracted", "in_progress"
    ]

    conn = connect(DB_FILE)
    query = """
        SELECT *
        FROM hermes_extract_list
        WHERE extracted = FALSE
    """
    df = pd.read_sql(query, conn)
    conn.close()

    for field in boolean_fields:
        if field in df.columns:
            df[field] = df[field].apply(lambda x: bool(x) if pd.notna(x) else None)

    records = df.to_dict(orient="records")
    random.shuffle(records)
    return records[:limit]

def mark_in_progress(sku: str) -> bool:
    """
    Try to set in_progress = TRUE for the given SKU.
    Return True if successfully marked (i.e., not already in progress),
    False if it was already in progress.
    """
    conn = connect(DB_FILE)
    cursor = conn.cursor()

    # Attempt update only if it's not already in progress
    cursor.execute("""
        UPDATE hermes_extract_list
        SET in_progress = TRUE
        WHERE sku = ? AND extracted = FALSE AND (in_progress IS NULL OR in_progress = FALSE)
    """, (sku,))
    conn.commit()
    updated_rows = cursor.rowcount
    conn.close()

    return updated_rows > 0

def clear_in_progress(sku: str) -> None:
    conn = connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE hermes_extract_list
        SET in_progress = FALSE,
            updated_at = CURRENT_TIMESTAMP
        WHERE sku = ?
    """, (sku,))
    conn.commit()
    conn.close()

def update_extract_list(sku: str) -> None:
    """Mark the given SKU as extracted in the database."""
    conn = connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE hermes_extract_list
        SET extracted = TRUE,
            updated_at = CURRENT_TIMESTAMP
        WHERE sku = ?
    """, (sku,))
    conn.commit()
    conn.close()

def insert_documents(products: List[Dict]) -> None:
    """
    Save a list of product documents into TinyDB, skipping duplicates by 'id'.
    """
    db = TinyDB(JSON_FILE)
    products_table = db.table("products")
    existing_ids = {doc["id"] for doc in products_table.all()}
    new_docs = [doc for doc in products if doc["id"] not in existing_ids]
    if new_docs:
        products_table.insert_multiple(new_docs)

def insert_document(product: Dict, is_raw: bool = False) -> None:
    """
    Insert a single product document into the appropriate table in TinyDB.
    - If 'is_raw' is False, it inserts into the 'products' table, checking for 'id'.
    - If 'is_raw' is True, it inserts into the 'products_raw' table without checking for 'id'.

    Args:
        product (Dict): The product document to insert.
        is_raw (bool): Flag to determine if the document is raw (defaults to False).
    """
    db = TinyDB(JSON_FILE)
    
    # Tables
    products_table = db.table("products")
    products_raw_table = db.table("products_raw")
    
    if is_raw:
        # If the product is raw, insert into the 'products_raw' table
        products_raw_table.insert(product)
    else:
        # If the product is not raw, check if the 'id' exists in the 'products' table
        if not products_table.contains(where("id") == product["id"]):
            # If the 'id' does not exist, insert into the 'products' table
            products_table.insert(product)

def initialize_offsets(market: str, category: str, offsets: list[int]) -> None:
    """Initialize the offset list for a given category only if it does not exist."""
    db = TinyDB(OFFSETS_TRACK_JSON_FILE)
    table = db.table("failed_offsets")

    record = table.get(where("market") == market)
    if not record:
        # Market doesn't exist yet, insert new record with category and offsets
        table.insert({
            "market": market,
            "categories": [{"category": category, "offsets": offsets}]
        })
        return

    # Market exists, check if category exists
    for cat in record["categories"]:
        if cat["category"] == category:
            # Category already initialized – do not reset
            return

    # Category not found – append it
    record["categories"].append({"category": category, "offsets": offsets})
    table.update(record, where("market") == market)

def get_failed_offsets(market: str, category: str) -> list[int]:
    db = TinyDB(OFFSETS_TRACK_JSON_FILE)
    table = db.table("failed_offsets")

    result = table.get(where("market") == market)
    if not result:
        return []

    for cat in result.get("categories", []):
        if cat.get("category") == category:
            return cat.get("offsets", [])

    return []

def add_failed_offsets(market: str, category: str, failed_offsets: list[int]) -> None:
    """Store or update failed offsets for a given market and category."""
    db = TinyDB(OFFSETS_TRACK_JSON_FILE)
    table = db.table("failed_offsets")

    record = table.get(where("market") == market)

    if not record:
        table.insert({
            "market": market,
            "categories": [{"category": category, "offsets": failed_offsets}]
        })
    else:
        updated = False
        for cat in record["categories"]:
            if cat["category"] == category:
                existing = set(cat.get("offsets", []))
                cat["offsets"] = list(existing.union(set(failed_offsets)))
                updated = True
                break
        if not updated:
            record["categories"].append({"category": category, "offsets": failed_offsets})
        table.update(record, where("market") == market)

def remove_ingested_offsets(market: str, category: str, ingested_offsets: list[int]) -> None:
    db = TinyDB(OFFSETS_TRACK_JSON_FILE)
    table = db.table("failed_offsets")

    record = table.get(where("market") == market)
    if not record:
        return

    for cat in record["categories"]:
        if cat["category"] == category:
            remaining = list(set(cat.get("offsets", [])) - set(ingested_offsets))
            cat["offsets"] = remaining
            break

    table.update(record, where("market") == market)

if __name__ == "__main__":
    pass
