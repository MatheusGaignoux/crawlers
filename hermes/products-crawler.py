import logging
import json
import argparse
import time
import sys

from datetime import datetime
from typing import Dict, List
from extractor import *
from loader import *
from config import logger

def product_pipeline() -> int:
    """
    Processes non-extracted products, inserts formatted data into TinyDB,
    and logs results.
    Returns the number of failed products.
    """
    pending_products = get_non_extracted()
    logger.info(f"Starting product extraction pipeline. {len(pending_products)} products to process.")
    start_time = time.time()

    success_count = 0
    failure_count = 0

    for context_data in pending_products:
        sku = context_data["sku"]
        url = context_data["url"]

        # Attempt to lock SKU — only proceed if we succeeded
        locked = mark_in_progress(sku)
        if not locked:
            logger.info(f"Skipping SKU {sku} — already in progress.")
            continue

        logger.info(f"Processing product: {sku}")

        try:
            product_soup = fetch_raw_page(url, "html")
            index = find_page_info_index(product_soup, "title")
            product_page = product_soup[index]["b"]

            document = prepare_hermes_product_info(product_page, context_data, url)

            insert_document(document)
            # insert_document(product_page, is_raw=True)  # optional
            update_extract_list(sku)
            clear_in_progress(sku)

            logger.info(f"Product {sku} extracted and saved.")
            success_count += 1
        except Exception as e:
            logger.error(f"Error processing product {sku}: {e}")
            clear_in_progress(sku)
            failure_count += 1
            continue

    remaining = len(get_non_extracted())
    elapsed = round(time.time() - start_time, 2)

    logger.info(f"Finished extraction: {success_count} success, {failure_count} failures, {remaining} remaining. Total time: {elapsed} seconds.")
    return failure_count

if __name__ == "__main__":
    try:
        failure_count = product_pipeline()
        if failure_count > 0:
            raise Exception(f"Product pipeline completed with {failure_count} failures.")
    except KeyboardInterrupt:
        logger.warning("Pipeline interrupted by user (KeyboardInterrupt).")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Unexpected error in product pipeline: {e}")
        sys.exit(1)
