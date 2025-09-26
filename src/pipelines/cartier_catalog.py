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
from src.transforms.cartier_transform import (
    get_non_extracted_offsets,
    update_offset_as_extracted,
    get_raw_catalog,
    transform_raw_catalog,
)

def offset_url(base_url, page_number):
    """Fetch the content of a specific page number from the base URL."""
    url = f"{base_url}?page={page_number}"
    return url

def catalog_crawler(market_source, category, method="selenium"):
    """Crawl the Cartier catalog for a specific market and category."""
    base_url = market_source["categories"][category]["url"]
    market = market_source.get("market", "unknown")
    brand = market_source.get("source", "cartier")
    logger = get_logger(market, brand)
    logger.info(f"Starting catalog crawling for category: {category} at {base_url}")
    start_time = time.time()
    source = brand
    offsets = get_non_extracted_offsets(source, category)
    # Log the number of offsets to process
    logger.info(f"Number of offsets to process for category '{category}': {len(offsets)}")
    for i in offsets:
        url = base_url if source in ("JPN", "CHN") else f"{base_url}?page={i}"
        logger.info(f"Fetching page {i} for category {category}.")
        # Fetch the raw page with the specified number of iterations
        soup = fetch_raw_page(url=url, method=method)
        products = get_raw_catalog(soup, market)
        prepared_products = transform_raw_catalog(products, market_source, logger, market)
        if prepared_products:
            insert_into_extract_list(prepared_products, market_source)
            logger.info(f"Loaded {len(products)} products for category {category} on page {i}.")
            update_offset_as_extracted(source, category, i)
    elapsed = round(time.time() - start_time, 2)
    logger.info(f"Catalog crawling completed for category {category}. Total time: {elapsed} seconds.")

if __name__ == "__main__":
    argparser = argparse.ArgumentParser(description="Cartier Catalog Crawler")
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
        choices=["selenium", "requests", "zenrows", "requests_html", "selenium_actions"],
        help="Method to fetch pages: 'selenium' or 'requests' (default: 'selenium')",
    )
    args = argparser.parse_args()

    with open(CONFIG_PATH, "r") as f:
        market_source = json.load(f)["sources"]["cartier"][args.market]

    #try:
    catalog_crawler(market_source, category=args.category, method=args.method)
    #except Exception as e:
    #    print(f"Error in catalog crawling: {e}")
    #    sys.exit(1)
    #print("Cartier catalog crawling completed.")
    #sys.exit(0)
