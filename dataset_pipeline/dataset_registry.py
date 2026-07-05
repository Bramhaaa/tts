import os

DATASET_REGISTRY = {
    "HinglishNorm": {
        "source": "GitHub (piyushmakhija5)",
        "citation": "Piyush Makhija, et al. 'A Corpus of Hindi-English Code Mixed Sentences for Text Normalization.' LREC 2020.",
        "license": "Open Source / Non-commercial Research Use",
        "type": "automatic",
        "download_urls": [
            "https://raw.githubusercontent.com/piyushmakhija5/hinglishNorm/master/dataset/hinglishNorm.json"
        ],
        "languages": ["hi", "en"],
        "description": "Human-annotated Hindi-English code-mixed social media corpus designed for text normalization."
    },
    "Google_Text_Normalization": {
        "source": "Google / Kaggle",
        "citation": "Richard Sproat and Navdeep Jaitly. 'RNN Approaches to Text Normalization: A Challenge.' Interspeech 2016.",
        "license": "Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)",
        "type": "manual",
        "download_urls": [],
        "languages": ["en", "ru", "pl"],
        "description": "Standard benchmark dataset containing pairs of written text and spoken form. Requires manual download from Kaggle due to authentication requirements."
    },
    "Bhashini_ULCA": {
        "source": "Bhashini / ULCA",
        "citation": "ULCA (Universal Language Contribution API), Bhashini Mission.",
        "license": "Government Open Data License - India (GODL)",
        "type": "manual",
        "download_urls": [],
        "languages": ["all-22"],
        "description": "Standardized parallel text/speech normalization records. Requires manual API key registration on data.bhashini.gov.in."
    }
}
