import sys
import os
import json
import argparse
import time

sys.path.append("..")
from src.config import get_logger
from src.config import SCRIPT_DIR, PROJECT_ROOT, CONFIG_PATH

from src.extractor import fetch_raw_page
from src.loader import insert_into_extract_list
from src.transforms.tiffany_transform import (
    get_number_of_products,
    get_raw_catalog,
    transform_raw_catalog,
    get_non_extracted_offsets,
    update_offset_as_extracted,
    get_url
)

def catalog_crawler(market_source, category, method="selenium"):
    """Crawl the Tiffany catalog for a specific market and category."""
    base_url = market_source["categories"][category]["url"]
    market = market_source.get("market", "unknown")
    brand = market_source.get("source", "tiffany")
    logger = get_logger(market, brand)
    logger.info(f"Starting catalog crawling for category: {category} at {base_url}")
    start_time = time.time()
    source = brand
    offsets = get_non_extracted_offsets(source, category)
    logger.info(f"Number of offsets to process for category '{category}': {len(offsets)}")
    for i in offsets:
        url = get_url(market, base_url, i)
        logger.info(f"Fetching page {i} for category {category}.")
        # Fetch the raw page with the specified number of iterations
        soup = fetch_raw_page(url=url, method=method)
        products = get_raw_catalog(soup, market)
        prepared_products = transform_raw_catalog(products, market_source, logger)
        if prepared_products:
            insert_into_extract_list(prepared_products, market_source)
            logger.info(f"Loaded {len(prepared_products)} products for category {category} on page {i}.")
            update_offset_as_extracted(source, category, i)
        else:
            logger.warning(f"No products found for category {category} on page {i} ({url}).")
    elapsed = round(time.time() - start_time, 2)
    logger.info(f"Catalog crawling completed for category {category}. Total time: {elapsed} seconds.")


if __name__ == "__main__":
    argparser = argparse.ArgumentParser(description="Tiffany Catalog Crawler")
    argparser.add_argument(
        "--market",
        type=str,
        required=True,
        help="Market key for the catalog (e.g., 'FRA')",
    )
    argparser.add_argument(
        "--category",
        type=str,
        required=True,
        help="Category key for the catalog (e.g., 'joaillerie')",
    )
    argparser.add_argument(
        "--method",
        type=str,
        default="selenium",
        choices=["selenium", "requests", "zenrows"],
        help="Method to fetch pages: 'selenium' or 'requests' (default: 'selenium')",
    )
    args = argparser.parse_args()

    with open(CONFIG_PATH, "r") as f:
        market_source = json.load(f)["sources"]["tiffany"][args.market]

    #try:
    catalog_crawler(market_source, category=args.category, method=args.method)
    #except Exception as e:
    #    print(f"Error in catalog crawling: {e}")
    #    sys.exit(1)
    #print("Cartier catalog crawling completed.")
    #sys.exit(0)
