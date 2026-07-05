import os
import json
from dataset_pipeline.config import PROCESSED_DIR, SUPPORTED_LANGUAGES, SUPPORTED_ENTITIES

def validate_jsonl_file(file_path: str) -> bool:
    """
    Validates a processed JSONL file against all quality and schema constraints.
    """
    print(f"Validating file: {file_path}...")
    if not os.path.exists(file_path):
        print(f"Error: File {file_path} does not exist.")
        return False
        
    errors = []
    seen = set()
    line_num = 0
    
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line_num += 1
            # 1. Malformed JSON
            try:
                record = json.loads(line)
            except Exception as e:
                errors.append(f"Line {line_num}: Malformed JSON. Error: {str(e)}")
                continue
                
            # 2. Missing fields
            required_fields = ["language", "entity_type", "raw_text", "normalized_text", "source", "metadata"]
            for field in required_fields:
                if field not in record:
                    errors.append(f"Line {line_num}: Missing required field '{field}'.")
                    
            if len(errors) > 50: # cap errors
                break
                
            # Stop validating individual records if schema is broken
            if any(f not in record for f in required_fields):
                continue
                
            # 3. Empty fields
            if not record["raw_text"].strip():
                errors.append(f"Line {line_num}: Empty 'raw_text'.")
            if not record["normalized_text"].strip():
                errors.append(f"Line {line_num}: Empty 'normalized_text'.")
                
            # 4. Invalid language code
            lang = record["language"]
            # Let's support language codes optionally prefixed with script or country
            base_lang = lang.split("_")[0].split("-")[0]
            if base_lang not in SUPPORTED_LANGUAGES and lang not in SUPPORTED_LANGUAGES:
                errors.append(f"Line {line_num}: Unsupported language code '{lang}'.")
                
            # 5. Invalid entity type
            entity = record["entity_type"]
            if entity not in SUPPORTED_ENTITIES:
                errors.append(f"Line {line_num}: Unsupported entity type '{entity}'.")
                
            # 6. Duplicate samples
            key = (record["language"], record["raw_text"], record["normalized_text"])
            if key in seen:
                errors.append(f"Line {line_num}: Duplicate sample found.")
            else:
                seen.add(key)
                
    if errors:
        print(f"Validation FAILED for {file_path} with {len(errors)} errors:")
        for err in errors[:10]:
            print(f"  {err}")
        if len(errors) > 10:
            print("  ... and more.")
        return False
        
    print(f"Validation PASSED for {file_path}. Checked {line_num} records.")
    return True

def run_validation():
    print("=== Starting Validation Pipeline ===")
    
    files = ["train.jsonl", "validation.jsonl", "test.jsonl"]
    all_ok = True
    
    for filename in files:
        path = os.path.join(PROCESSED_DIR, filename)
        ok = validate_jsonl_file(path)
        if not ok:
            all_ok = False
            
    if all_ok:
        print("\n=== Validation Pipeline Passed ===")
    else:
        print("\n=== Validation Pipeline FAILED ===")
        raise ValueError("One or more processed datasets failed validation constraints.")

if __name__ == "__main__":
    run_validation()
