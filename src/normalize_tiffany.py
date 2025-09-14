import json

def normalize_skus(skus):
    """
    Normalize a list of SKUs by splitting strings with commas into distinct entries.
    """
    normalized_skus = []
    for sku in skus:
        # Divide a string com base na vírgula e remove espaços em branco
        split_skus = [s.strip() for s in sku.split(",")]
        normalized_skus.extend(split_skus)
    return normalized_skus

def transform_jsonl(input_file, output_file):
    """
    Transform the 'skus' field in a .jsonl file by normalizing its values.
    
    Args:
        input_file (str): Path to the input .jsonl file.
        output_file (str): Path to the output .jsonl file.
    """
    with open(input_file, "r") as infile, open(output_file, "w") as outfile:
        for line in infile:
            # Parse cada linha como JSON
            record = json.loads(line)
            
            # Verifica se o campo 'skus' existe e aplica a transformação
            if "skus" in record and isinstance(record["skus"], list):
                record["skus"] = normalize_skus(record["skus"])
            
            # Escreve o registro transformado no arquivo de saída
            outfile.write(json.dumps(record) + "\n")

# Exemplo de uso
input_file = "exports/Tiffany_FRA_export_20250903.jsonl"  # Substitua pelo caminho do arquivo de entrada
output_file = "exports/Tiffany_FRA_export_20250903_1.jsonl"  # Substitua pelo caminho do arquivo de saída
transform_jsonl(input_file, output_file)