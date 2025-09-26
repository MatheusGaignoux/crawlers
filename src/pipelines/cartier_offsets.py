import sys
import argparse
import json

sys.path.append("..")

from src.transforms.cartier_transform import (
    get_number_of_products,
    get_num_of_iterations,
    create_offsets_list,
)
from src.config import CONFIG_PATH

def offsets(market, category, method="selenium"):
    base_url = market_source["categories"][category]["url"]
    market = market_source.get("market", "unknown")
    brand = market_source.get("source", "cartier")
    source = brand
    
    # Passo 1: Obter o número total de produtos
    total_products = get_number_of_products(base_url, market, method)
    print(f"Total products for category '{category}': {total_products}")

    # Passo 2: Calcular o número de páginas necessárias
    num_pages = get_num_of_iterations(total_products)
    print(f"Total pages needed: {num_pages}")

    # Passo 3: Criar o arquivo JSON com os offsets
    create_offsets_list(num_pages, source, category)
    print(f"Offsets JSON created for source '{source}' with {num_pages} pages.")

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

    offsets(market=args.market, category=args.category, method=args.method)