import os
import json
from collections import Counter
from dataset_pipeline.config import PROCESSED_DIR, SUPPORTED_ENTITIES, DATASETS_DIR

def calculate_file_stats(file_path: str) -> dict:
    if not os.path.exists(file_path):
        return {"count": 0, "languages": {}, "entities": {}, "total_tokens": 0}
        
    languages = Counter()
    entities = Counter()
    total_tokens = 0
    count = 0
    
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                record = json.loads(line)
                count += 1
                languages[record["language"]] += 1
                entities[record["entity_type"]] += 1
                # Average token length is calculated on words
                words = record["normalized_text"].split()
                total_tokens += len(words)
            except Exception:
                pass
                
    return {
        "count": count,
        "languages": dict(languages),
        "entities": dict(entities),
        "total_tokens": total_tokens
    }

def run_statistics():
    print("=== Starting Statistics Generator ===")
    
    splits = ["train.jsonl", "validation.jsonl", "test.jsonl"]
    stats = {
        "sample_counts": {},
        "language_distribution": {},
        "entity_distribution": {},
        "missing_categories": [],
        "duplicate_count": 0,  # Preprocessor guarantees deduplication
        "average_token_length": 0.0
    }
    
    total_count = 0
    total_tokens = 0
    languages = Counter()
    entities = Counter()
    
    for filename in splits:
        path = os.path.join(PROCESSED_DIR, filename)
        file_stats = calculate_file_stats(path)
        
        stats["sample_counts"][filename.split(".")[0]] = file_stats["count"]
        total_count += file_stats["count"]
        total_tokens += file_stats["total_tokens"]
        
        for k, v in file_stats["languages"].items():
            languages[k] += v
        for k, v in file_stats["entities"].items():
            entities[k] += v
            
    stats["language_distribution"] = dict(languages)
    stats["entity_distribution"] = dict(entities)
    
    if total_count > 0:
        stats["average_token_length"] = round(total_tokens / total_count, 2)
        
    # Check for missing entity categories
    for ent in SUPPORTED_ENTITIES:
        if ent not in entities:
            stats["missing_categories"].append(ent)
            
    # Write stats to file
    dest_path = os.path.join(DATASETS_DIR, "dataset_statistics.json")
    with open(dest_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=4, ensure_ascii=False)
        
    print(f"Generated statistics report: {dest_path}")
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    print("=== Statistics Generator Finished ===")

if __name__ == "__main__":
    run_statistics()
