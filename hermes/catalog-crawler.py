import logging
import json
import argparse
import time
import os
import sys

from datetime import datetime
from typing import Dict, List
from extractor import *
from loader import *
from config import logger, BASE_DIR

def api_category_list_pipeline(
    base_soup: Dict, category: str, market: str,
    base_path: str, crawler_metadata: Dict
) -> list[int]:
    """Processes API offsets for a category and returns the failed ones."""
    
    offsets_to_process = get_failed_offsets(market, category)

    failed_offsets = []
    successful_offsets = []

    for offset in offsets_to_process:
        url = (
            f"https://bck.hermes.com/products?"
            f"category={category}&sort=relevance&offset={offset}&pagesize=48&locale=fr_fr"
        )
        try:
            api_soup = fetch_raw_page(url, "api")
            insert_into_extract_list(base_path, api_soup["products"]["items"], crawler_metadata)
            logger.info(f"Offset {offset} for category '{category}' market '{market}' processed successfully.")
            successful_offsets.append(offset)
        except Exception as e:
            logger.error(f"Failed to fetch offset {offset} for category '{category}' market '{market}': {e}")
            failed_offsets.append(offset)

    if successful_offsets:
        remove_ingested_offsets(market, category, successful_offsets)

    return failed_offsets

def category_list_pipeline(market: str, category: str = None) -> None:
    total_start = time.time()

    logger.info(f"Starting category pipeline for market '{market}'" + (f", category '{category}'." if category else "."))

    config_path = os.path.join(BASE_DIR, "config", "product_crawlers.json")
    with open(config_path, "r", encoding="utf-8") as f:
        crawlers = json.load(f)

    if category:
        for cat in crawlers["sources"][market]["categories"]:
            if cat["category"] == category:
                crawlers["sources"][market]["categories"] = [{"category": category, "url": cat["url"]}]
                break
        else:
            raise ValueError(f"Category '{category}' not found for market '{market}'.")

    base_path = crawlers["sources"][market]["url"]
    create_hermes_extract_list()

    report = {
        "market": market,
        "failed_categories": []
    }

    for cat in crawlers["sources"][market]["categories"]:
        cat_name = cat["category"]
        start_time = time.time()

        failed_offsets = []

        try:
            url = cat["url"]
            html_soup = fetch_raw_page(url, "html")

            # Register offset 0 on tracking DB
            # Fetch and initialize all API offsets
            total_index = find_page_info_index(html_soup, "total")
            total = html_soup[total_index]["b"]["total"]
            all_api_offsets = [i for i in range(48, total + 1, 48)]
            initialize_offsets(market, cat_name, [0] + all_api_offsets)  # include offset 0 in full list

            index = find_page_info_index(html_soup, "products")
            product_list = html_soup[index]["b"]["products"]["items"]
            insert_into_extract_list(base_path, product_list, crawlers["sources"][market])

            # Offset 0 was successful
            remove_ingested_offsets(market, cat_name, [0])
        except Exception as e:
            logger.exception(f"Failed to fetch base HTML page (offset 0) for category '{cat_name}' in market '{market}': {e}")
            initialize_offsets(market, cat_name, [0])  # ensure category exists in tracking
            report["failed_categories"].append({
                "category": cat_name,
                "failed_offsets": [0]
            })
            continue  # Skip API phase

        try:
            api_failed_offsets = api_category_list_pipeline(
                html_soup,
                cat_name,
                market,
                base_path,
                crawlers["sources"][market]
            )
            failed_offsets.extend(api_failed_offsets)
        except Exception as e:
            logger.exception(f"Exception occurred during API pipeline for category '{cat_name}' in market '{market}': {e}")
            failed_offsets.append("exception")

        elapsed = round(time.time() - start_time, 2)

        if failed_offsets:
            logger.error(
                f"Category '{cat_name}' in market '{market}' completed with failed offsets: {failed_offsets}"
            )
            report["failed_categories"].append({
                "category": cat_name,
                "failed_offsets": failed_offsets
            })
        else:
            logger.info(f"Finished category '{cat_name}' in market '{market}'. Time: {elapsed} seconds.")

    total_elapsed = round(time.time() - total_start, 2)

    if report["failed_categories"]:
        error_summary = (
            f"Category pipeline failed for market '{market}' with issues in the following categories:\n" +
            "\n".join(
                f" - {cat['category']}: {cat['failed_offsets']}" for cat in report["failed_categories"]
            )
        )
        logger.error(error_summary)
        raise Exception(error_summary)
    else:
        logger.info(f"Finished category pipeline for market '{market}'. Total time: {total_elapsed} seconds.")

if __name__ == "__main__":
    try:
        parser = argparse.ArgumentParser(description="Run Hermes category scraper.")
        parser.add_argument("--market", required=True, help="Market key (e.g., 'FRA')")
        parser.add_argument("--category", help="Specific category to extract")
        args = parser.parse_args()

        category_list_pipeline(market=args.market, category=args.category)

    except KeyboardInterrupt:
        logger.warning("Category pipeline interrupted by user (KeyboardInterrupt).")
        sys.exit(130)  # 130 is standard for KeyboardInterrupt
    except Exception as e:
        logger.exception(f"Unexpected error in category pipeline: {e}")
        sys.exit(1)  # Non-zero exit code signals failure to Airflow
