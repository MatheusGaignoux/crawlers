import os
import sys
import json
import random
import re

sys.path.append("..")

from src.extractor import fetch_raw_page
from datetime import datetime
from typing import Dict
from src.config import BASE_DIR

# SEC.1 - URL SPECIFICATION FUNCTIONS
# Each 'market' has a different way to query throughout the URL.  
def get_url_are(base_url, iteration):
    return f"{base_url}?&p={iteration}"

def get_url_usa_fra(base_url, iteration):
    return f"{base_url}?page={iteration}"

def get_url_cn(base_url, iteration):
    return f"{base_url}&page={iteration}"

# Choice one and serve a unified interface.
def get_url(market, base_url, iteration):
    choices = {
        "USA": get_url_usa_fra,
        "FRA": get_url_usa_fra,
        "ARE": get_url_are,
        "KOR": get_url_usa_fra,
        "CHN": get_url_cn
    }
    if market in choices:
        return choices[market](base_url, iteration)
    else:
        raise ValueError(f"Market {market} not supported for URL generation.")

# SEC.2 - NUMBER OF ITEMS TO PROCESS HELPER FUNCTIONS
# Find the number of items in a given page for each market.
def get_number_of_products_usa_fra(base_url: str) -> int:
    page = fetch_raw_page(base_url)
    return int(page.find("span", class_="ais-Stats-text").get_text(strip=True).split(" ")[0])

def get_number_of_products_are(base_url: str) -> int:
    page = fetch_raw_page(base_url)
    return int(page.find("span", class_="toolbar-number").get_text(strip=True))

def get_number_of_products_kr(base_url: str) -> int:
    page = fetch_raw_page(base_url)
    return int(page.find("span", class_="ais-Stats-text").get_text(strip=True).split(" ")[0].replace(",", ""))

def get_number_of_products_cn(base_url: str) -> int:
    page = fetch_raw_page(base_url, method="requests")
    return page["data"]["totalProducts"]

def get_number_of_products(base_url: str, market: str) -> int:
    choices = {
        "USA": get_number_of_products_usa_fra,
        "FRA": get_number_of_products_usa_fra,
        "ARE": get_number_of_products_are,
        "KOR": get_number_of_products_kr,
        "CHN": get_number_of_products_cn
    }
    if market in choices:
        return choices[market](base_url)
    else:
        raise ValueError(f"Market {market} not supported for product count extraction.")

# SEC.3 - OFFSETS FUNCTIONS
# Offsets help us to not process the same page more than once.
# These functions keep in disk the processed ones. So in case of failure we can resume.
def get_num_of_iterations(total_products, products_per_page=60) -> int:
    """
    Calculate the number of pages needed to display all products,
    assuming each page contains up to 60 products.
    """
    # Use divisão inteira e arredondamento para cima para calcular o número de páginas
    num_pages = (total_products + products_per_page - 1) // products_per_page
    return num_pages

def create_offsets_list(iterations, source, category):
    """Create a JSON file with offsets in the format {1: false, 2: false, ...}."""
    # Step 1: Create the dictionary
    offsets = {i: False for i in range(1, iterations + 1)}
    
    # Step 2: Ensure the 'offsets' directory exists
    path = os.path.join(BASE_DIR, "offsets")
    os.makedirs(path, exist_ok=True)
    
    # Step 3: Save the dictionary as a JSON file
    file_path = os.path.join(path, f"{source}_{category}.json")
    with open(file_path, "w") as json_file:
        json.dump(offsets, json_file, indent=4)

def get_non_extracted_offsets(source, category):
    """Read the JSON file and return a list of numbers with value False."""
    path = os.path.join(BASE_DIR, "offsets")
    file_path = os.path.join(path, f"{source}_{category}.json")
    
    # Step 1: Check if the file exists
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The file {file_path} does not exist.")
    
    # Step 2: Load the JSON data
    with open(file_path, "r") as json_file:
        offsets = json.load(json_file)
    
    # Step 3: Filter and return the keys with value False
    non_extracted = [key for key, value in offsets.items() if not value]
    random.shuffle(non_extracted)
    return non_extracted

def update_offset_as_extracted(source, category, offset):
    """Update the JSON file to set the value of the given offset to True."""
    path = os.path.join(BASE_DIR, "offsets")
    file_path = os.path.join(path, f"{source}_{category}.json")
    
    # Step 1: Check if the file exists
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"The file {file_path} does not exist.")
    
    # Step 2: Load the JSON data
    with open(file_path, "r") as json_file:
        offsets = json.load(json_file)
    
    # Step 3: Update the specific offset to True
    if str(offset) in offsets:
        offsets[str(offset)] = True
    else:
        raise KeyError(f"The offset {offset} does not exist in the file.")
    
    # Step 4: Save the updated dictionary back to the JSON file
    with open(file_path, "w") as json_file:
        json.dump(offsets, json_file, indent=4)

# SEC.4 - RAW CATALOG EXTRACTION AND TRANSFORMATION FUNCTIONS
# Each market has a different way to display the products in the catalog page.
# These functios return the raw product slots/grids.
def get_raw_catalog_usa_fra(soup) -> list:
    return soup.find("ol", class_="ais-InfiniteHits-list row product-grid").find_all("div", class_="product js-gtm-product-tile")

def get_raw_catalog_are(soup) -> list:
    return soup.find_all("div", class_="item product product-item product-card _has-multiple")

def get_raw_catalog_kr(soup) -> list:
    return soup.find_all("div", class_="product js-gtm-product-tile")

def get_raw_catalog_cn(soup) -> list:
    return soup["data"]["items"]

def get_raw_catalog(soup, market) -> list:
    choices = {
        "USA": get_raw_catalog_usa_fra,
        "FRA": get_raw_catalog_usa_fra,
        "ARE": get_raw_catalog_are,
        "KOR": get_raw_catalog_kr,
        "CHN": get_raw_catalog_cn
    }
    if market in choices:
        return choices[market](soup)
    else:
        raise ValueError(f"Market {market} not supported for raw catalog extraction.")

# Required fields:
# - sku (str)
# - name (str)
# - url (str)
# - price (float)
# - previewUrl (str)
# If not available, set to None or empty string. They will be updated after fetching product page.
def transform_raw_catalog_usa_fra(products_metadata, market_source, logger=None):
    """Transform the raw catalog into a list of products with the required fields from EN site versions."""
    product_list = []
    for product_slot in products_metadata:
        try:
            product_dict = json.loads(product_slot.find("div", class_="gtm-selectitem-data").attrs["data-gtm"])
            id = product_dict["item_id"]
            name = product_dict["item_name"]
            price = product_dict["item_price"]
            material = product_dict["item_material"]
            color = product_dict["item_color"]
            aria_label = name.split(":")[-1]
            # Robust URL extraction
            a_tag = product_slot.find("a", {"aria-label": aria_label})
            url = None
            if a_tag and a_tag.has_attr("href"):
                url = a_tag["href"]
            elif product_slot.find("a", class_="quickview"):
                url = product_slot.find("a", class_="quickview")["href"]
            if not url:
                raise ValueError(f"URL not found for product with id {id}")
            preview_url = product_slot.find("img", {"alt": aria_label}).attrs["src"] if product_slot.find("img", {"alt": aria_label}) and product_slot.find("img", {"alt": aria_label}).has_attr("src") else None
            categories = [
                value for key, value in product_dict.items() if key.startswith("item_category") and value
            ]
            extracted = False
            logger.info(f"Processed product: {name} ({id})")

            product_list.append({
                # Keep in mind that in Tiffany there is no sku displayed on the product listing page.
                # Using id as sku for now, will be updated after fetching product page.
                "sku": id,
                "name": name,
                "url": url,
                "previewUrl": preview_url,
                "price": price,
                "market": market_source.get("market"),
                "currency": market_source.get("currency"),
                "source": market_source.get("source"),
                "extracted": extracted,
                "extras": {"categories": categories, "color": color, "material": material}
            })
        except ValueError as e:
            logger.error(e)
            logger.error(f"Skipping product with id {id} due to missing URL.")
            continue

    return product_list

def transform_raw_catalog_are(products_metadata, market_source, logger=None):
    product_list = []
    for product_slot in products_metadata:
        try:
            name = product_slot.find("div", class_="product-item-title product-item-name").get_text(strip=True)
            url = product_slot.find("a", class_="product-item-link").attrs["href"]
            match = re.search(r"-([a-zA-Z0-9]+)\.html$", url)
            sku = product_slot.attrs["data-pid"]
            # preview_url = product_slot.find("div", class_="slick-slide slick-current slick-active").find("img").attrs["src"]
            preview_url = product_slot.find_all("span", class_="product-image-wrapper")[0].find("img").attrs["src"]
            price = product_slot.find("span", class_="price").get_text(strip=True).replace("D", "").replace(",","")
            extracted = False
            logger.info(f"Processed product: {name} ({sku})")
            product_list.append({
                "url": url,
                "previewUrl": preview_url,
                "name": name,
                "sku": sku,
                "price": price,
                "market": market_source.get("market"),
                "currency": market_source.get("currency"),
                "source": market_source.get("source"),
                "extracted": extracted,
                "extras": {}
            })
        
        except ValueError as e:
            logger.error(e)
            logger.error(f"Skipping product due to extraction error.")
            continue

    return product_list

def transform_raw_catalog_kr(products_metadata, market_source, logger=None):
    product_list = []
    for product_slot in products_metadata:
        try:
            id = product_slot.attrs["data-pid"]
            product_dict = json.loads(product_slot.find("div", class_="gtm-selectitem-data").attrs["data-gtm"])
            url = product_slot.find("div", class_="tile-body").find("a", class_="link").attrs["href"]
            match = re.search(r"-([a-zA-Z0-9]+)\.html$", url)
            if match:
                sku = match.group(1) # like: grp07790
            preview_url = product_slot.find("picture").find("source").attrs["srcset"].split(",")[0].split(" ")[0]
            name = product_dict["item_name"].split(":")[-1]
            price = product_dict["price"]
            categories = [cat.lower() for cat in [product_dict["item_category"], product_dict["item_category2"], product_dict["item_category3"], product_dict["item_category4"], product_dict["item_category5"]] if cat]
            color = product_dict["item_color"]
            material = product_dict["item_material"]
            collection = product_dict.get("item_brand", "")
            extras = {}
            extras["color"] = color
            extras["material"] = material
            extras["collection"] = collection
            # Clean categories
            categories.append(re.sub(r"[®™]", "", collection).lower())
            categories = list(set(categories)) # Remove duplicates
            extras["categories"] = categories
            extracted = False
            logger.info(f"Processed product: {name} ({sku})")

            product_list.append({
                "sku": sku,
                "url": url,
                "previewUrl": preview_url,
                "name": name,
                "price": price,
                "market": market_source.get("market"),
                "currency": market_source.get("currency"),
                "source": market_source.get("source"),
                "extracted": extracted,
                "extras": extras
            })
        except ValueError as e:
            logger.error(e)
            logger.error(f"Skipping product due to extraction error.")
            continue

    return product_list

def transform_raw_catalog_cn(products_metadata, market_source, logger=None):
    product_list = []
    for product_slot in products_metadata:
        sku = product_slot["sku"]
        url = f"https://tcojd.tiffany.cn/rest/cn/V1/catalog/product/{sku}"
        name = product_slot["nameEn"] or product_slot["name"]
        # Ensure the price can handle both string and numeric types
        price = product_slot["price"]
        if isinstance(price, str):
            # If price is a string, clean unwanted characters
            price = price.replace("¥", "").replace(",", "").strip()
        # Convert the price to a numeric type (float or int)
        price = float(price)
        preview_url = product_slot["defaultImage"]
        skus = list(set([sku] + [x.get("sku").lower() for x in product_slot.get("childProducts", []) if x.get("sku")]))
        extras = {}
        extras["skus"] = skus
        extracted = False
        logger.info(f"Processed product: {name} ({sku})")
        product_list.append({
            "sku": sku,
            "url": url,
            "previewUrl": preview_url,
            "name": name,
            "price": price,
            "market": market_source.get("market"),
            "currency": market_source.get("currency"),
            "source": market_source.get("source"),
            "extracted": extracted,
            "extras": extras
        })

    return product_list

def transform_raw_catalog(products_metadata, market_source, logger=None):
    choices = {
        "USA": transform_raw_catalog_usa_fra,
        "FRA": transform_raw_catalog_usa_fra,
        "ARE": transform_raw_catalog_are,
        "KOR": transform_raw_catalog_kr,
        "CHN": transform_raw_catalog_cn
    }
    if market_source.get("market") in choices:
        return choices[market_source.get("market")](products_metadata, market_source, logger)
    else:
        raise ValueError(f"Market {market_source.get('market')} not supported for raw catalog transformation.")

# SEC.5 - PRODUCT PAGE EXTRACTION AND TRANSFORMATION FUNCTIONS
# Process the product page to extract the required fields.
# Required fields:
# - skus (list)
# - description (str)
# Other fields are exchangeable between these functions and the catalog ones.
def extract_tiffany_product_content_usa_fra(product_soup):
    """
    Extracts product content for Tiffany product pages robustly.
    Returns dict with skus (list) and description (str).
    Handles missing fields and variant logic gracefully.
    """
    description = ""
    skus = []
    try:
        script_tag = product_soup.find("script", type="application/ld+json", id="schemaInfo")
        if script_tag:
            data = json.loads(script_tag.get_text(strip=True))
            description = data.get("description", "")
    except Exception:
        description = ""

    sku = None
    try:
        sku_divs = [
            x.get_text(strip=True).split(": ", 1)[-1]
            for x in product_soup.find_all("div", class_="attribute-value-pdp")
            if x.get_text(strip=True).startswith("SKUs:") or x.get_text(strip=True).startswith("SKU") 
        ]
        if sku_divs:
            sku = sku_divs[0]
    except Exception:
        sku = None
    if sku:
        skus.append(sku)
        try:
            variants = product_soup.find_all("button", class_="basic-attribute js-basic-attr sizeVariationAxis selectable js-secondary-swatch")
            for variant in variants:
                attr_val = variant.attrs.get("data-attr-value")
                if attr_val and len(sku) > 4:
                    skus.append(sku[:-4] + attr_val)
        except Exception:
            pass
    else:
        raise ValueError("SKU not found in product page. Extraction failed.")
    
    preview_url = None
    img_preview_slot = product_soup.find("img", class_="d-block img-fluid")
    if img_preview_slot and img_preview_slot.has_attr("src"):
        preview_url = img_preview_slot["src"]

    return {
        "skus": skus,
        "description": description,
        "product_page_preview_url": preview_url
    }

def extract_tifanny_product_content_are(product_soup, logger=None):
    """
    Extracts product content for Tiffany product pages robustly.
    Ensures that 'sku' is always present and handles missing fields gracefully.
    """
    # Extract SKU (mandatory field)
    sku_tag = product_soup.find("div", "product attribute sku")
    if not sku_tag:
        raise ValueError("SKU not found in product page.")
    sku = sku_tag.find("div", class_="value").get_text(strip=True)

    # Extract additional SKUs (optional)
    skus = [sku.lower()]  # Start with the main SKU
    script_tag = product_soup.find("script", {"data-role": "msrp-info-template"})
    if script_tag:
        try:
            offers_data = json.loads(script_tag.find_next_sibling().get_text(strip=True))
            additional_skus = [x["sku"] for x in offers_data.get("offers", {}).get("offers", [])]
            skus.extend([s.lower() for s in additional_skus if s != sku])
        except (json.JSONDecodeError, AttributeError, KeyError):
            logger.warning("Failed to parse additional SKUs.")

    # Extract preview URL (optional)
    preview_url = None
    img_tag = product_soup.find("img", class_="fancy-gallery__main__image")
    if img_tag:
        preview_url = img_tag.attrs.get("src", None)

    # Extract description and material (optional)
    description = ""
    material = ""
    desc_strong_tag = product_soup.find("strong", class_="type desc-title")
    if desc_strong_tag:
        desc_div = desc_strong_tag.find_next_sibling("div")
        if desc_div:
            desc_lines = desc_div.get_text(separator="\n").split("\n")
            if len(desc_lines) > 0:
                description = desc_lines[0].strip()
            
    # Material
    material = ""
    material_tag = product_soup.find("div", class_="product attribute extended shown")
    if material_tag:
        material = material_tag.find("div").get_text(strip=True).replace("in ", "").split(",")[0].strip()

    # Collection. Extract this from name.
    collection_tag = product_soup.find("span", class_="collection-content")
    original_collection = collection_tag.get_text(strip=True) if collection_tag else ""
    collection = re.sub(r"[®™]", "", original_collection)

    # Categories
    categories = []
    # Find the comment and the script for additional categories
    comment = product_soup.find(string="Analytics Added by Mageplaza GTM ")
    if comment:
        try:
            script_content = comment.find_next("script").get_text(strip=True)
            # Extract the JSON data from the script
            json_data = json.loads(script_content.split("\n")[-1].strip(");").strip())
            additional_categories = json_data.get("items", [{}])[0].get("category", "").split("/")
            additional_categories = [cat.strip().lower() for cat in additional_categories if cat.strip()]
        except (json.JSONDecodeError, AttributeError, IndexError, KeyError) as e:
            logger.warning(f"Failed to parse additional categories: {e}")
            additional_categories = []

    breadcrumb_tags = product_soup.find("div", class_="breadcrumbs shown")
    if breadcrumb_tags:
        categories = [tag.get_text(strip=True) for tag in breadcrumb_tags.find_all("a")[1:]]  # Skip the first 'Home' link
    categories.append(collection)
    categories.extend(additional_categories)
    categories = [re.sub(r"[®™]", "", cat).lower() for cat in categories if cat]
    categories = list(set(categories))  # Remove duplicates

    return {
        "skus": skus,
        "description": description,
        "material": material,
        "prouct_page_preview_url": preview_url,
        "categories": categories,
        "original_collection": original_collection,
        "collection": collection
    }

def extract_tifffany_product_content_kr(product_soup):
    skus = []
    sku = product_soup.find("span", class_="product-id d-none").get_text(strip=True).lower()
    skus.append(sku)

    description = ""
    script_tag = product_soup.find("script", {"id": "schemaInfo", "type": "application/ld+json"})
    data = json.loads(script_tag.get_text(strip=True)) if script_tag else {}
    if data:
        description = data.get("description", "")

    product_image_tag = product_soup.find("Product Image - Primary")
    preview_url = product_image_tag.find("img").attrs["src"].split(",")[0].split(" ")[0] if product_image_tag else None
    
    return {
        "skus": skus,
        "description": description,
        "prouct_page_preview_url": preview_url
    }

def extract_tiffany_product_content_cn(product_soup):
    # Description
    description_tag = product_soup.find("p", class_="detail-intro__content tw-font-book")
    description = description_tag.get_text(strip=True)
    spec_tag = description_tag.find_next("ul", "detail-intro__spec").find_all("span", class_="text-adjust")
    specs = " ".join([x.get_text(strip=True) for x in spec_tag[1:]])
    description = f"{description} {specs}"

    # preview_url
    preview_url = product_soup.find("div", class_="image-container").find("img").attrs["src"]

    # Collection
    collection_tag = product_soup.find("div", class_="series tw-font-sterling-light")
    collection = re.sub(r"[®™]", "", collection_tag.get_text(strip=True).replace("系列", "").strip())

    # Categories
    categories = []
    categories.append(collection.lower())

    # Material
    material_tag = product_soup.find("div", class_="title-info tw-font-book")
    material = material_tag.find("div", "material").get_text(strip=True) if material_tag.find("div", "material") else ""

    # skus
    skus = []
    sku_tag_1 = product_soup.find("div", class_="style actived full-mode")
    sku_tag_2 = product_soup.find("div", class_="style actived")
    sku_tag = sku_tag_1 if sku_tag_1 else sku_tag_2
    sku = sku_tag.attrs["data-track-item-master-id"].lower()
    skus.append(sku)

    return {
        "skus": [],
        "description": description,
        "material": material,
        "product_page_preview_url": preview_url,
        "collection": collection,
        "categories": [collection.lower()] if collection else []
    }

def extract_tiffany_product_content_cn_v2(product_soup):
    # Description 
    description = product_soup["data"]["description"]

    # skus
    sku = product_soup["data"]["sku"]
    skus =  []

    # Real url:
    url = f"https://www.tiffany.cn/item/{sku}"

    # preview_url
    preview_url = product_soup["data"]["defaultImage"]

    # Collection
    # Extract the "seriesTitle" from the "data" dictionary in product_soup
    # If "seriesTitle" does not exist, default to an empty string
    collection = product_soup["data"].get("seriesTitle", "")

    # Check if "seriesTitle" is None and convert it to an empty string
    if collection is None:
        collection = ""

    # Remove the substring "系列" (if present) and strip any leading or trailing whitespace
    collection = re.sub(r"[®™]", "", collection.replace("系列", "").strip())

    # Categories
    categories = []
    categories.append(collection.lower()) if collection else []

    # Material
    material = product_soup["data"].get("material", {}).get("label", "")

    return {
        "skus": skus,
        "description": description,
        "material": material,
        "product_page_preview_url": preview_url,
        "collection": collection,
        "categories": categories,
        "url": url
    }

def extract_tiffany_product_content(product_soup, market):
    choices = {
        "USA": extract_tiffany_product_content_usa_fra,
        "FRA": extract_tiffany_product_content_usa_fra,
        "ARE": extract_tifanny_product_content_are,
        "KOR": extract_tifffany_product_content_kr,
        "CHN": extract_tiffany_product_content_cn_v2,
    }
    if market in choices:
        return choices[market](product_soup)

# SEC.6 - FINAL PRODUCT PREPARATION FUNCTION
# Prepare the final product dictionary to be indexed.
def prepare_tiffany_product_info(product: Dict) -> Dict:
    """
    Prepares and formats product information for Tiffany products.

    Args:
        product (Dict): A dictionary containing raw product data.

    Returns:
        Dict: A dictionary with the formatted product information.
    """
    # Combine categories from "extras" with the "collection" field, if it exists
    product["categories"] = product.get("extras", {}).get("categories", []) + product.get("categories", [])
    # Extract the color from "extras" or default to an empty string
    product["color"] = product.get("extras", {}).get("color", "")
    # Extract the material from "extras" or fallback to the top-level "material" field
    product["material"] = product.get("extras", {}).get("material") or product.get("material", "")

    # Extract the collection from the name if it exists
    collection = product.get("extras", {}).get("collection") or product.get("collection", "")
    original_collection = product.get("original_collection") or collection
    product["collection"] = re.sub(r"[®™]", "", collection)
    # Remove the collection name from the product name if it exists
    if collection and collection in product["name"]:
        product["name"] = product["name"].replace(original_collection, "").strip()

    # Define the keys to include in the product details
    product_details_keys = [
        "description",
        "color",
        "material",
        "collection"
    ]

    # Build a list of product details as key-value pairs
    product_details = [
        {"key": key, "value": product.get(key)} 
        for key in product_details_keys
    ]

    # Return the formatted product information
    return {
        "_id": product["id"],  # Unique identifier for the product
        "objectID": product["source"] + "_" + product["sku"],  # Unique object ID combining source and SKU
        "name": product["name"],  # Product name
        "skus": product["skus"] or product.get("extras").get("skus", []),  # List of SKUs associated with the product
        "source": product["source"],  # Source of the product data
        "brandId": 536,  # Placeholder for the brand ID (Tiffany's ID)
        "market": product["market"],  # Market where the product is sold
        "price": {
            "original_price": product["price"],  # Original price of the product
            "original_currency": product["currency"]  # Currency of the price
        },
        "categories": product["categories"],  # List of categories the product belongs to
        "productDetails": product_details,  # List of product details (description, color, material)
        "url": product["url"],  # URL of the product page
        "previewUrl": product.get("preview_url") or product.get("product_page_preview_url", ""),  # URL of the product preview image
        "indexed_at": datetime.now().isoformat()  # Timestamp of when the product was indexed
    }

if __name__ == "__main__":
    pass
