import os
import json
import argparse
import regex as re
from pymongo import MongoClient
from dotenv import load_dotenv

from datetime import datetime

def clean_unicode(text):
    # Remove espaços invisíveis e caracteres de controle Unicode comuns
    text = re.sub(r'[\u200b\u00a0\u202f\u2060\u180e\uFEFF]', '', text)
    # Remove todos os espaços Unicode (exceto espaço normal) e outros invisíveis
    text = re.sub(r'\p{Zs}+', ' ', text)
    # Remove quebras de linha (\n) e retornos de carro (\r)
    text = text.replace('\n', '').replace('\r', '')
    return text

def export_mongo_to_jsonl(source, output_path=None):
    """
    Exporta documentos do MongoDB filtrando por 'source', remove o campo '_id' e duplicatas, e salva em JSON Lines.
    A collection é definida automaticamente como <source>_ready_to_push.
    """
    load_dotenv()
    mongo_host = os.getenv("MONGO_CRAWLERS_HOSTNAME", "localhost")
    mongo_port = int(os.getenv("MONGO_CRAWLERS_PORT", 27017))
    mongo_db = os.getenv("MONGO_CRAWLERS_DB", "crawlers")
    mongo_user = os.getenv("MONGO_ROOT_USER", None)
    mongo_password = os.getenv("MONGO_ROOT_PASSWORD", None)

    if mongo_user and mongo_password:
        mongo_uri = f"mongodb://{mongo_user}:{mongo_password}@{mongo_host}:{mongo_port}"
    else:
        mongo_uri = f"mongodb://{mongo_host}:{mongo_port}/{mongo_db}"
    client = MongoClient(mongo_uri)
    db = client[mongo_db]
    mongo_collection = f"{source}_ready_to_push"
    collection = db[mongo_collection]

    # Define o caminho de saída
    if output_path is None:
        export_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports")
        os.makedirs(export_dir, exist_ok=True)
        today = datetime.now().strftime("%Y%m%d")
        output_path = os.path.join(export_dir, f"{source}_export_{today}.jsonl")

    # Busca documentos filtrando por source
    cursor = collection.find({"source": source})
    seen = set()

    with open(output_path, "w", encoding="utf-8") as f:
        for doc in cursor:
            doc.pop("_id", None)
            # Remove duplicatas pelo JSON serializado
            doc_str = json.dumps(doc, sort_keys=True, ensure_ascii=False)
            doc_str = clean_unicode(doc_str)
            if doc_str not in seen:
                seen.add(doc_str)
                f.write(doc_str + "\n")
    print(f"Exported {len(seen)} unique documents to {output_path}")
    client.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export MongoDB documents to JSON Lines by source, removing _id and duplicates.")
    parser.add_argument("--source", required=True, help="Source value to filter (e.g., Cartier_FRA)")
    args = parser.parse_args()
    export_mongo_to_jsonl(args.source)
