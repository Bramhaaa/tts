# Indic Text Normalization Dataset Inventory

This directory hosts the raw and processed datasets used by the Multilingual Text Normalization framework.

---

## Dataset Directory Structure

```
datasets/
├── raw/                      # Raw download files (e.g., hinglishNorm.json)
├── processed/                # Standardized JSONL splits (train, validation, test)
├── cache/                    # Temporary cache folder
├── README.md                 # This file
└── dataset_statistics.json   # Computed metrics and category distributions
```

---

## Dataset Details & Inventory

| Dataset | Source / Download Location | Supported Languages | Preprocessing & Standardization Steps | License & Citation |
| :--- | :--- | :--- | :--- | :--- |
| **HinglishNorm** | [GitHub Repository](https://github.com/piyushmakhija5/hinglishNorm) | `hi`, `en` (Code-mixed) | 1. Ingest consolidated JSON list.<br>2. Strip surrounding whitespaces.<br>3. Map "Short Form" tags to `ABBREVIATION` and others to `CODE_MIXED_TEXT`. | **License:** Research Non-commercial Use<br>**Citation:** Makhija et al., 2020. *'A Corpus of Hindi-English Code Mixed Sentences for Text Normalization'* |
| **Google Text Normalization** | [Kaggle Challenge](https://www.kaggle.com/c/text-normalization-challenge-english-language) (Manual) | `en`, `ru`, `pl` | 1. Ingest manually downloaded CSV chunks.<br>2. Map semantic classes (PLAIN, DATE, Cardinals, etc.) to standard tags.<br>3. Validate schema types. | **License:** CC BY-SA 4.0<br>**Citation:** Sproat & Jaitly, 2016. *'RNN Approaches to Text Normalization: A Challenge'* |
| **Bhashini / ULCA** | [ULCA Portal](https://data.bhashini.gov.in) (Manual) | All 22 Scheduled Languages | 1. Parse JSON transcripts list.<br>2. Validate text ranges.<br>3. Extract canonical standard forms. | **License:** Government Open Data License (GODL)<br>**Citation:** National Language Translation Mission, Bhashini |

---

## Execution Command
To run the full download, preprocessing, validation, and statistics compilation pipeline, execute:
```bash
python3 -m dataset_pipeline.run_pipeline
```
