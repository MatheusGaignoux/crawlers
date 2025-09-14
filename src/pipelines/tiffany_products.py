import sys
import time
import argparse

sys.path.append("..")

from src.loader import (get_non_extracted, mark_in_progress, clear_in_progress, update_extracted, insert_document)
from src.transforms.tiffany_transform import extract_tiffany_product_content, prepare_tiffany_product_info
from src.config import get_logger
from src.extractor import fetch_raw_page


def product_crawler(market, method="selenium"):
    logger = get_logger(market, "tiffany")
    logger.info(f"Starting product crawler for market: {market}")
    source = f"Tiffany_{market}"
    pending_products = get_non_extracted(source)
    logger.info(f"Starting product extraction pipeline. {len(pending_products)} products to process.")
    start_time = time.time()
    success_count = 0
    failure_count = 0

    for context_data in pending_products:
        id = context_data["id"]
        sku = context_data["sku"]
        url = context_data["url"]
        # Attempt to lock SKU — only proceed if we succeeded
        locked = mark_in_progress(source, id)
        if not locked:
            logger.info(f"Skipping SKU {sku} — already in progress.")
            continue
        logger.info(f"Processing product: {sku}")
        try:
            product_soup = fetch_raw_page(url, method=method)
            product = context_data | extract_tiffany_product_content(product_soup, market)
            document = prepare_tiffany_product_info(product)
            insert_document(source, document, logger)
            update_extracted(source, id)
            clear_in_progress(source, id)
            success_count += 1
        except Exception as e:
            logger.error(f"Error processing product {sku}: {e}")
            clear_in_progress(source, id)
            failure_count += 1
            continue

    remaining = len(get_non_extracted(source, 5000))
    elapsed = round(time.time() - start_time, 2)
    logger.info(f"Finished extraction: {success_count} success, {failure_count} failures, {remaining} remaining. Total time: {elapsed} seconds.")
    return failure_count

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Tiffany products crawler for a given market.")
    parser.add_argument("--market", required=True, help="Market key (e.g., 'USA')")
    parser.add_argument("--method", help="Method to fetch pages (default: selenium)", default="selenium")
    args = parser.parse_args()
    try:
        failure_count = product_crawler(args.market, args.method)
        if failure_count > 0:
            raise Exception(f"Product pipeline completed with {failure_count} failures.")
    except KeyboardInterrupt:
        print("Pipeline interrupted by user (KeyboardInterrupt).")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error in product pipeline: {e}")
        sys.exit(1)
