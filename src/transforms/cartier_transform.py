import os
import sys
import json
import random
import re

sys.path.append("..")

from itertools import zip_longest
from urllib.parse import parse_qs
from datetime import datetime
from typing import Dict
from src.extractor import fetch_raw_page
from src.config import BASE_DIR

def num_prod_en_catalog(soup):
    """Get the number of products in the USA/ARE catalog."""
    return int(
        "".join(filter(str.isdigit,soup
            .find("div", class_="search-results__toolbar-count col-6 col-md-6 font-family--serif")
            .find("span")
            .get_text(strip=True)
            .split(" ")[0]
            .replace(",", "")
    )))

def num_prod_fra_catalog(soup):
    """Get the number of products in the FRA catalog."""
    return int(soup.find_all("span", class_="totalResultsCount")[0].text.strip())

def num_prod_jp_catalog(soup):
    # return int(soup.find("span", class_="heading-count").get_text(strip=True))
    return 1

def num_prod_cn_catalog(soup):
    return 1

def get_number_of_products(url, market, method="selenium"):
    """Get the number of cartier products from the soup object."""
    # Extract the number of items from the totalResultsCount span
    # and calculate the number of iterations needed
    soup = fetch_raw_page(url, method=method)
    choices = {
        "USA": num_prod_en_catalog,
        "ARE": num_prod_en_catalog,
        "FRA": num_prod_fra_catalog,
        "JPN": num_prod_jp_catalog,
        "CHN": num_prod_cn_catalog,
        "KOR": num_prod_en_catalog
    }
    n_items = choices.get(market, lambda x: 0)(soup)
    return n_items

def get_num_of_iterations(total_products):
    """
    Calculate the number of pages needed to display all products,
    assuming each page contains up to 24 products.
    """
    products_per_page = 24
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
    if source == "JPN":
        return [1]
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

def get_raw_catalog_fra(soup):
    items = soup.find_all("li", class_="search__product-item")
    products_metadata = []
    for item in enumerate(items, start=1):
        products_metadata.append(item[1])

    return products_metadata

def get_raw_catalog_en(soup):
    items = soup.find_all("div", class_="product-grid__item col-6 col-md-3")
    img_pkgs = soup.find_all("div", class_="product-tile__media-container component-overlay component-overlay--center")
    items = items[-24:]
    img_pkgs = img_pkgs[-24:] if img_pkgs else []
    items_pkg = (items, img_pkgs)
    return items_pkg

def get_raw_catalog_jp(soup):
    grid = soup.find("div", class_="row pl-list plp-row-list")
    items = grid.find_all("div", class_="col-sm-3 col-xs-6 grid-item-parent plp-grid")
    items_pkg = (items, [])
    return items_pkg

def get_raw_catalog_cn(soup):
    grid_1 = soup.find_all("div", class_="columns_three worksflex2 works_md works_mds")
    grid_2 = soup.find_all("div", class_="columns_three worksflex2 works_mds")
    grid = grid_1 + grid_2
    return grid

def get_raw_catalog(soup, market):
    choices = {
        "USA": get_raw_catalog_en,
        "ARE": get_raw_catalog_en,
        "FRA": get_raw_catalog_fra,
        "JPN": get_raw_catalog_jp,
        "CHN": get_raw_catalog_cn,
        "KOR": get_raw_catalog_en
    }
    return choices.get(market, lambda x: [])(soup)

def transform_raw_catalog_fra(products_metadata, market_source, logger=None):
    """Transform the raw catalog into a list of products with the required fields from FRA site version."""
    product_list = []
    for product_slot in products_metadata:
        product = product_slot.find("product-slot").attrs
        url = product["data-url"]
        part_number = product["data-partnumber"]
        name = json.loads(product["data-info"])["name"]
        price = float(json.loads(product.get("data-price"))["fullPrice"])
        try:
            img_set = products_metadata.find_all("img")[0].get("data-srcset")
            preview_url = img_set.split(",")[-1].strip().split(" ")[0]
        except:
            preview_url = product.get("data-image-template", "").replace("{width}", "960").replace("{view}", "img1")

        extras = json.loads(product.get("data-ytos-track-product-data", "{}"))
        extras["data-image-template"] = product.get("data-image-template", "")
        extras["data-image-views"] = product.get("data-image-views", "")
        # Use product_cod10 if available, otherwise fallback to product_cod8
        sku = product["data-refnumber"] or extras["product_cod10"].upper() or extras["product_cod8"].upper()
        # Remove the first two characters "CR" from the beginning of the sku string, if present
        if sku.startswith("CR"):
            sku = sku[2:]
        extracted = False
        logger.info(f"Processed product: {name} ({sku})")

        product_list.append({
            "sku": sku,
            "name": name,
            "url": url,
            "previewUrl": preview_url,
            "price": price,
            "market": market_source.get("market"),
            "currency": market_source.get("currency"),
            "source": market_source.get("source"),
            "extracted": extracted,
            "extras": extras
        })

    return product_list

def transform_raw_catalog_en(products_metadata, market_source, logger=None):
    """Transform the raw catalog into a list of products with the required fields from EN site versions."""
    product_list = []
    base_url = "https://www.cartier.com"
    skus_preview = {}
    for img_product_slot in products_metadata[1]:
        img_tag = img_product_slot.find("img") if img_product_slot else None
        sku = img_product_slot.find("div", class_="product-tile__packshots").attrs.get("data-pid", "")
        preview_url = None
        if img_tag and img_tag.has_attr("data-src"):
            preview_url = img_tag.attrs.get("data-src", "").strip()
        skus_preview[sku] = preview_url
    for product_slot in products_metadata[0]:
        product_dict = product_slot.find("div", class_="product-tile__body").find("a", class_="product-tile__anchor").attrs
        name = product_slot.find("div", class_="product-tile__body").find("a", class_="product-tile__anchor").get_text(strip=True)
        sku = product_dict.get("data-tracking-id", "").strip()
        url = base_url + product_dict.get("href", "").strip()
        price_tag = product_slot.find("span", class_="value")
        if price_tag is not None and price_tag.has_attr("content"):
            price = float(price_tag.attrs["content"])
        else:
            price = 0.0
        preview_url = product_dict.get("data-preview", "").strip()
        if not preview_url and sku in skus_preview:
            preview_url = skus_preview[sku]
        elif not preview_url:
            preview_url = None 
        extracted = False

        logger.info(f"Processed product: {name} ({sku})")

        product_list.append({
            "sku": sku,
            "name": name,
            "url": url,
            "previewUrl": preview_url,
            "price": price,
            "market": market_source.get("market"),
            "currency": market_source.get("currency"),
            "source": market_source.get("source"),
            "extracted": extracted,
            "extras": {}
        })

    return product_list

def transform_raw_catalog_jp(products_metadata, market_source, logger=None):
    product_list = []
    base_url = "https://www.cartier.jp"
    for product_slot in products_metadata[0]:
        product_dict = product_slot.find("a", class_="prod-link js-scrollga-enable").attrs
        extras = json.loads(product_dict["data-ee-products"])[0]
        url = base_url + product_dict["href"]
        image_slot = product_slot.find("div", class_="image-block sqr-ratio") or product_slot.find("div", class_="image-block sqr-ratio image-with-bg")
        preview_url = base_url + image_slot.find("div", {"data-media": "(min-width: 992px)"}).attrs["data-src"]
        name = product_dict["data-ga-product-name"] or extras["name"]
        sku = product_dict["data-ga-product-ref"] or extras["productRef"] or extras["id"]
        price = float(extras["price"])
        categories = [extras["productCollection"].strip().lower(), extras["productVertical"].lower(), extras["category"].lower()]
        extras["collection"] = extras.get("productCollection", "").strip()
        extras["categories"] = [c for c in categories if c]
        extracted = False
        product_list.append({
            "sku": sku,
            "name": name,
            "url": url,
            "previewUrl": preview_url,
            "price": price,
            "market": market_source.get("market"),
            "currency": market_source.get("currency"),
            "source": market_source.get("source"),
            "extracted": extracted,
            "extras": extras
        })

    return product_list

def transform_raw_catalog_cn(products_metadata, market_source, logger=None):
    product_list = []
    for product_slot in products_metadata:
        product_dict = product_slot.find("div", class_="swiper-slide swiper-slide-active").find("a").attrs
        name = product_dict["title"].replace("\n", "")
        url = "https://www.cartier.cn" + f"{product_dict["href"]}"
        sku = product_dict["href"].replace("/creation/", "")
        preview_url = product_slot.find("img").attrs["src"]
        price = re.sub(r"￥|,", "",product_slot.find("div", class_="works_price line-h24 fl fl_cen size_16").get_text(strip=True)).strip()
        if price == "询价":
            price = 0.0
        extras = {}
        extracted = False
        logger.info(f"Processed product: {name} ({sku})")

        product_list.append({
            "name": name, 
            "sku": sku, 
            "url": url, 
            "previewUrl": preview_url, 
            "price": price, 
            "market": market_source.get("market"),
            "currency": market_source.get("currency"),
            "source": market_source.get("source"),
            "extracted": extracted,
            "extras": extras
        })

    return product_list

def transform_raw_catalog(products_metadata, market_source, logger=None, market=None):
    choices = {
        "USA": transform_raw_catalog_en,
        "ARE": transform_raw_catalog_en,
        "FRA": transform_raw_catalog_fra,
        "JPN": transform_raw_catalog_jp,
        "CHN": transform_raw_catalog_cn,
        "KOR": transform_raw_catalog_en
    }
    return choices.get(market, lambda x, y, z: [])(products_metadata, market_source, logger)

def extract_cartier_product_content_fra(product_soup):
    skus = []
    try:
        item_info = product_soup.find("item-info", class_="item-info availability-ready")
        if item_info and item_info.has_attr("data-refnumber-skus"):
            skus_data = item_info.attrs.get("data-refnumber-skus")
            if skus_data:
                skus = list(json.loads(skus_data).values())
    except Exception:
        pass
    description = ""
    try:
        script_tag = product_soup.find('script', type='application/ld+json')
        application_content = json.loads(script_tag.string.strip())[0]
        description = application_content.get("description", "").replace("#", "").replace("\xa0", "")
    except Exception:
        pass
    return {
        "skus": skus, 
        "description": description
    }

def extract_cartier_product_content_en(product_soup):
    # SKUs
    skus = []
    select_tag = product_soup.find("select")
    if select_tag:
        sku_tags = select_tag.find_all("option")
        if sku_tags:
            for tag in sku_tags[1:]:
                skus.append(parse_qs(tag.attrs["value"])["pid"][0].lower())

    # Description
    description = ""
    try:
        description = product_soup.find("span", class_="pdp-main__description-full").find("span").text.strip()
    except Exception:
        pass

    # Material and Categories
    scripts = product_soup.find_all('script', type='application/ld+json')
    material = json.loads(scripts[0].get_text(strip=True)).get("description") if scripts else ""
    categories = [x.get("name") for x in json.loads(scripts[1].get_text(strip=True)).get("itemListElement", [{}])] if scripts and len(scripts) > 1 else []
    # categories_tag = product_soup.find_all("a", class_="breadcrumbs__anchor link--secondary") 
    # if categories_tag:
    #     for cat in categories_tag[1:]:
    #         categories.append(cat.attrs["title"]) 
    
    # Preview URL
    preview_url = None
    img_tag = product_soup.find("img", class_="product-gallery__img component-overlay component-overlay--center object-fit--contain full-stretch-image")
    if img_tag and img_tag.has_attr("src"):
        preview_url = img_tag.attrs.get("src")
    
    return {
        "skus": skus, 
        "description": description,
        "categories": categories,
        "material": material,
        "product_page_preview_url": preview_url 
    }

def extract_cartier_product_content_jp(product_soup):
    paragraphs_tag = product_soup.find("div", class_="tabbed-content__content-column-wrapper")
    description = ""
    if paragraphs_tag:
        paragraphs = paragraphs_tag.find_all("p", class_="paragraph")
        description = " ".join(p.get_text(strip=True) for p in paragraphs)
    skus = []
    skus_slot = product_soup.find("span", class_="btn-select-wrapper")
    if skus_slot:
        options = skus_slot.find_all("option")[1:]
        skus = [opt.attrs["data-refid"].lower() for opt in options]

    material_tag = product_soup.find("div", class_="c-pdp__cta-section--product-tags js-pdp__cta-section--product-tags")
    material = material_tag.get_text(strip=True).replace("\n", " ") if material_tag else ""

    return {
        "skus": skus,
        "description": description,
        "material": material
    }

def extract_cartier_product_content_cn(product_soup):
    # Skus
    sku = product_soup.find("span", class_="bianhao").get_text(strip=True)
    skus = []
    sizes_box = product_soup.find("div", class_="pd_t_26 size_16 color6e line_he12 re pdp_size_box")
    if sizes_box:
        sizes = sizes_box.find_all("div", class_="swiper-slide this")
        skus = [size.attrs["sizes_txt"].lower() for size in sizes]

    skus = [sku.lower()] + [s for s in skus if s != sku]

    # Description
    description = product_soup.find("p", {"id": "introducetxt"}).get_text(strip=True).replace("\n", " ")

    # Material
    material = product_soup.find("div", class_="size_16 color6e line_he16 pd_t_23 works_color").get_text(strip=True)

    # Preview URL
    preview_url = None
    img_box = product_soup.find("div", class_="pdp_kv_img")
    if img_box:
        preview_url = img_box.find("img").attrs["src"]

    # Categories
    categories = []
    path_categories = product_soup.find("div", class_="car_pdp_site_txt")
    if path_categories:
        categories = path_categories.get_text(strip=True).replace("首页/", "").split("/")

    return {
        "skus": skus,
        "description": description,
        "material": material,
        "product_page_preview_url": preview_url,
        "categories": categories
    }

def extract_cartier_product_content(product_soup, market):
    choices = {
        "USA": extract_cartier_product_content_en,
        "ARE": extract_cartier_product_content_en,
        "FRA": extract_cartier_product_content_fra,
        "JPN": extract_cartier_product_content_jp,
        "CHN": extract_cartier_product_content_cn,
        "KOR": extract_cartier_product_content_en
    }
    return choices.get(market, lambda x: {"skus": [], "description": ""})(product_soup)

def prepare_cartier_product_info(product: Dict) -> Dict:
    extras = product.get("extras", {})
    categories = []
    if product.get("market") == "FRA":
        categories = [cat for cat in [extras.get("product_eng_micro"), extras.get("product_eng_category"), extras.get("product_eng_collection")] if cat is not None]
    elif product.get("market") == "JPN":
        categories = extras.get("categories", [])
    product["categories"] = list(set([cat.lower() for cat in categories + product.get("categories", []) + [extras.get("collection", "").lower()] if cat]))
    product["color"] = extras.get("product_eng_color", "") or ""
    product["material"] = extras.get("product_eng_jewelmaterial") or product.get("material") or ""
    product["collection"] = extras.get("collection") or product.get("collection", "") or ""

    product_details_keys = [
        "description",
        "color",
        "material",
        "collection"
    ]

    product_details = [
        {"key": key, "value": product.get(key)} 
        for key in product_details_keys
    ]

    # Guarantee product["sku"] is the first element in skus
    skus = [product["sku"].lower()] + [s for s in product["skus"] if s != product["sku"].lower()]
    return {
        "_id": product["id"],
        "objectID": product["source"] + "_" + product["sku"],
        "name": product["name"],
        "skus": skus,
        "source": product["source"],
        "brandId": 495,  # Placeholder for brand ID
        "market": product["market"],
        "price": {
            "original_price": product["price"],
            "original_currency": product["currency"]
        },
        "categories": product["categories"],
        "productDetails": product_details,
        "url": product["url"],
        "previewUrl": product.get("preview_url") or product.get("product_page_preview_url", ""),
        "indexed_at": datetime.now().isoformat()
    }

if __name__ == "__main__":
    pass