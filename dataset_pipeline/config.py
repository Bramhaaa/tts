import os

# Root directory of the repository
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Dataset paths
DATASETS_DIR = os.path.join(BASE_DIR, "datasets")
RAW_DIR = os.path.join(DATASETS_DIR, "raw")
PROCESSED_DIR = os.path.join(DATASETS_DIR, "processed")
CACHE_DIR = os.path.join(DATASETS_DIR, "cache")

# Create directories if they do not exist
for path in [DATASETS_DIR, RAW_DIR, PROCESSED_DIR, CACHE_DIR]:
    os.makedirs(path, exist_ok=True)

# Pipeline configurations
RANDOM_SEED = 42
TRAIN_SPLIT = 0.8
VAL_SPLIT = 0.1
TEST_SPLIT = 0.1

# 22 Scheduled Indian Languages supported in the framework
SUPPORTED_LANGUAGES = {
    "hi", "ta", "bn", "as", "gu", "kn", "mr", "or", "pa", "te", "ml", "ur",
    "kok", "sa", "ne", "brx", "doi", "mai", "sat", "mni", "kas", "sd"
}

# 17 Semantic entity types supported by the pipeline
SUPPORTED_ENTITIES = {
    "CARDINAL", "ORDINAL", "DECIMAL", "FRACTION", "DATE", "TIME", "CURRENCY",
    "MEASURE", "TELEPHONE", "PINCODE", "EMAIL", "URL", "ABBREVIATION",
    "ACRONYM", "ROMAN_NUMERALS", "MIXED_SCRIPT", "CODE_MIXED_TEXT"
}
