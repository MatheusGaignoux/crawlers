import sys
import time
import argparse

sys.path.append("..")

from src.loader import (get_non_extracted, mark_in_progress, clear_in_progress, update_extracted, insert_document)
from src.transforms.cartier_transform import prepare_cartier_product_info, extract_cartier_product_content
from src.config import get_logger
from src.extractor import fetch_raw_page

def product_crawler(market, method="selenium"):
    logger = get_logger(market, "cartier")
    logger.info(f"Starting product crawler for market: {market}")
    pendding_products = get_non_extracted(f"Cartier_{market}")
    logger.info(f"Starting product extraction pipeline. {len(pendding_products)} products to process.")
    start_time = time.time()
    success_count = 0
    failure_count = 0

    for context_data in pendding_products:
        source = context_data["source"]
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
            product = context_data | extract_cartier_product_content(product_soup, market)
            document = prepare_cartier_product_info(product)
            insert_document(source, document, logger)
            update_extracted(source, id)
            clear_in_progress(source, id)
            success_count += 1
        except Exception as e:
            logger.error(f"Error processing product {sku}: {e}")
            clear_in_progress(source, id)
            failure_count += 1
            continue

    remaining = len(get_non_extracted(f"Cartier_{market}", 5000))
    elapsed = round(time.time() - start_time, 2)
    logger.info(f"Finished extraction: {success_count} success, {failure_count} failures, {remaining} remaining. Total time: {elapsed} seconds.")
    return failure_count

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Cartier products crawler for a given market.")
    parser.add_argument("--market", required=True, help="Market key (e.g., 'FRA')")
    parser.add_argument("--method", help="Method to fetch pages: 'selenium' or 'requests' (default: 'selenium')", default="selenium")
    args = parser.parse_args()
    try:
        failure_count = product_crawler(args.market, args.method)
        if failure_count > 0:
            raise Exception(f"Product pipeline completed with {failure_count} failures.")
    except KeyboardInterrupt:
        logger = get_logger(args.market, "cartier")
        logger.warning("Pipeline interrupted by user (KeyboardInterrupt).")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Unexpected error in product pipeline: {e}")
        sys.exit(1)
