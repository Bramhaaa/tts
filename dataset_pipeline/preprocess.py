import os
import json
import random
import yaml
from dataset_pipeline.config import RAW_DIR, PROCESSED_DIR, RANDOM_SEED, TRAIN_SPLIT, VAL_SPLIT, TEST_SPLIT

def clean_text(text: str) -> str:
    if not text:
        return ""
    # Standardize whitespace
    return " ".join(text.strip().split())

def parse_hinglish_norm(file_path: str) -> list:
    """
    Parses HinglishNorm JSON dataset.
    """
    records = []
    if not os.path.exists(file_path):
        return records
        
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        
    for item in data:
        raw = clean_text(item.get("inputText", ""))
        normalized = clean_text(item.get("normalizedText", ""))
        tags = item.get("tags", "")
        
        if not raw or not normalized:
            continue
            
        # Determine entity type based on tags
        entity_type = "CODE_MIXED_TEXT"
        if "Short Form" in tags or "Spelling Mistake" in tags:
            entity_type = "ABBREVIATION"
            
        records.append({
            "language": "hi",
            "entity_type": entity_type,
            "raw_text": raw,
            "normalized_text": normalized,
            "source": "HinglishNorm",
            "metadata": {
                "id": item.get("id"),
                "tags": tags
            }
        })
    return records

def parse_google_norm_manual(file_path: str) -> list:
    """
    Parses Google Text Normalization files if placed manually in raw/
    Supports CSV/TSV format.
    """
    records = []
    if not os.path.exists(file_path):
        return records
        
    # Standard CSV reading
    import csv
    with open(file_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None) # skip header
        for row in reader:
            if len(row) >= 3:
                entity_class = row[0].strip().upper()
                before = row[1].strip()
                after = row[2].strip()
                
                # Map Google classes to unified entity types
                class_mapping = {
                    "PLAIN": "CARDINAL",
                    "PUNCT": "PUNCTUATION",
                    "DATE": "DATE",
                    "LETTERS": "ACRONYM",
                    "CARDINAL": "CARDINAL",
                    "VERBATIM": "CARDINAL",
                    "DECIMAL": "DECIMAL",
                    "MEASURE": "MEASURE",
                    "MONEY": "CURRENCY",
                    "ORDINAL": "ORDINAL",
                    "TIME": "TIME",
                    "TELEPHONE": "TELEPHONE",
                    "ELECTRONIC": "URL",
                    "FRACTION": "FRACTION",
                    "DIGIT": "CARDINAL",
                    "ADDRESS": "PINCODE"
                }
                
                records.append({
                    "language": "en",
                    "entity_type": class_mapping.get(entity_class, "CARDINAL"),
                    "raw_text": before,
                    "normalized_text": after,
                    "source": "Google_Text_Normalization",
                    "metadata": {}
                })
    return records

def parse_bhashini_ulca_manual(file_path: str) -> list:
    """
    Parses Bhashini ULCA JSON exports if placed manually.
    """
    records = []
    if not os.path.exists(file_path):
        return records
        
    # Assuming ULCA JSON format: list of dicts with text and target keys
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        for item in data:
            raw = clean_text(item.get("text", ""))
            normalized = clean_text(item.get("target", ""))
            lang = item.get("language", "hi")
            
            if not raw or not normalized:
                continue
                
            records.append({
                "language": lang,
                "entity_type": "CARDINAL",  # default fallback
                "raw_text": raw,
                "normalized_text": normalized,
                "source": "Bhashini_ULCA",
                "metadata": {}
            })
    return records

def run_preprocessing_pipeline():
    print("=== Starting Preprocessing Pipeline ===")
    
    all_records = []
    
    # 1. Process HinglishNorm
    hinglish_file = os.path.join(RAW_DIR, "hinglishNorm.json")
    if os.path.exists(hinglish_file):
        print("Preprocessing HinglishNorm...")
        records = parse_hinglish_norm(hinglish_file)
        all_records.extend(records)
        print(f"HinglishNorm: Extracted {len(records)} records.")
        
    # 2. Process manual files if any
    for file in os.listdir(RAW_DIR):
        path = os.path.join(RAW_DIR, file)
        if "google" in file.lower() and file.endswith(".csv"):
            print(f"Preprocessing manual Google Text Normalization file: {file}...")
            records = parse_google_norm_manual(path)
            all_records.extend(records)
            print(f"Google Norm: Extracted {len(records)} records.")
        elif "ulca" in file.lower() and file.endswith(".json"):
            print(f"Preprocessing manual Bhashini ULCA file: {file}...")
            records = parse_bhashini_ulca_manual(path)
            all_records.extend(records)
            print(f"Bhashini ULCA: Extracted {len(records)} records.")

    # Deduplicate records to prevent duplicate examples across splits
    seen = set()
    deduped_records = []
    for r in all_records:
        key = (r["language"], r["raw_text"], r["normalized_text"])
        if key not in seen:
            seen.add(key)
            deduped_records.append(r)
            
    print(f"Total unique records extracted: {len(deduped_records)} (Discarded {len(all_records) - len(deduped_records)} duplicates)")
    
    # Shuffle and partition using seed for reproducibility
    random.seed(RANDOM_SEED)
    random.shuffle(deduped_records)
    
    n = len(deduped_records)
    train_end = int(n * TRAIN_SPLIT)
    val_end = train_end + int(n * VAL_SPLIT)
    
    train_records = deduped_records[:train_end]
    val_records = deduped_records[train_end:val_end]
    test_records = deduped_records[val_end:]
    
    # Write splits
    splits = {
        "train.jsonl": train_records,
        "validation.jsonl": val_records,
        "test.jsonl": test_records
    }
    
    for filename, records in splits.items():
        dest_path = os.path.join(PROCESSED_DIR, filename)
        with open(dest_path, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"Generated {dest_path} with {len(records)} samples.")
        
    print("=== Preprocessing Pipeline Finished ===")

if __name__ == "__main__":
    run_preprocessing_pipeline()
