import requests
import json
import time
import random
import hashlib
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Any, Dict, Optional, Union
from config import BASE_DIR

def html_data(response: requests.Response) -> Any:
    """Extract JSON from <script> tag in HTML response."""
    soup = BeautifulSoup(response.content.decode("latin-1"), "html.parser")
    json_data = soup.find("script", {"id": "hermes-state", "type": "application/json"})
    return json.loads(json_data.string)

def api_data(response: requests.Response) -> Any:
    """Parse and return JSON from API response."""
    response.encoding = "latin-1"
    return response.json()

def fetch_raw_page(url: str, fetch_type: str, max_retries: int = 3) -> Any:
    """Fetch page using ZenRows and parse with given method."""
    if fetch_type not in {"html", "api"}:
        raise ValueError(f"Invalid fetch_type '{fetch_type}'. Use 'html' or 'api'.")

    apikey = open(f"{BASE_DIR}/config/zenrows", "r", encoding="utf-8").read()
    params = {
        "url": url,
        "apikey": apikey,
        "js_render": "true",
        "premium_proxy": "true",
        "proxy_country": "us"
    }

    fetch_function = {"html": html_data, "api": api_data}[fetch_type]

    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get("https://api.zenrows.com/v1", params=params)
            response.raise_for_status()
            return fetch_function(response)
        except (requests.RequestException, AttributeError, json.JSONDecodeError) as e:
            print(f"[Error] Attempt {attempt}: {e}")
        finally:
            if 'response' in locals():
                response.close()
        time.sleep(random.uniform(5, 10))

    raise Exception(f"Failed to fetch page after {max_retries} attempts: {url}")

def find_page_info_index(page_soup: Dict, page_key: str) -> Optional[str]:
    """Finds index in JSON where page_key is nested under 'b'."""
    for key in page_soup:
        try:
            if "b" in page_soup[key] and page_key in page_soup[key]["b"]:
                return key
        except (TypeError, AttributeError):
            continue
    return None

def hash_url(url: str) -> str:
    """Generate a SHA-256 hex digest from a URL."""
    return hashlib.sha256(url.encode()).hexdigest()

def prepare_hermes_product_info(product_page: Dict[str, Any], context_data: Dict[str, Any], url: str) -> Dict[str, Any]:
    """
    Prepares product data for Elasticsearch indexing, including unique ID.

    Args:
        product_page (Dict[str, Any]): Raw product data from Hermes.
        context_data (Dict[str, Any]): Contextual data such as source, market, and currency.
        url (str): Full product URL.

    Returns:
        Dict[str, Any]: Formatted document with unique ID for Elasticsearch.
    """
    # Extracting product details
    name = product_page.get("title", "Unnamed Product")
    
    # Get the list of variant sizes, defaulting to an empty list if not present
    sizes = product_page.get("variants", {}).get("sizes", [])

    # Extract SKUs from sizes, ignoring any None values and duplicates of the main SKU
    variant_skus = [x.get("sku") for x in sizes if x.get("sku") != product_page.get("sku")]

    # Combine the main product SKU with variant SKUs, ensuring the main SKU is first
    skus = [product_page.get("sku")] + variant_skus
    
    price = product_page.get("price")
    categories = product_page.get("categories", [])
    preview_url = context_data.get("previewUrl", "")
    
    # Product details keys
    product_details_keys = [
        "productCode",
        "moreColors",
        "size",
        "avgColor",
        "isColorless",
        "departmentCode",
        "familyCode",
        "divisionCode",
        "priceType",
        "slug",
        "secondId",
        "personalize",
        "stock.ecom",
        "stock.retail",
        "stock.hasVariantInEcomStock",
        "stock.displayOnly"
    ]
    
    # Prepare the product details list
    product_details = [
        {"key": key, "value": context_data.get(key)} 
        for key in product_details_keys
    ]
    
    # Build the final product dictionary
    return {
        "id": hash_url(url),  # Used as _id in Elasticsearch
        "name": name,
        "skus": skus,
        "source": context_data.get("source"),
        "brandId": 487,  # Hardcoded as specified
        "market": context_data.get("market"),
        "price": {
            "original_price": price,
            "original_currency": context_data.get("currency")
        },
        "categories": categories,
        "productDetails": product_details,
        "url": url,
        "previewUrl": preview_url,
        "indexed_at": datetime.now().isoformat()
    }

if __name__ == "__main__":
    pass
