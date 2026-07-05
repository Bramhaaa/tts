# Dataset Preprocessing and Acquisition Pipeline

A reproducible pipeline to acquire, preprocess, validate, and compile statistics for multilingual text normalization datasets.

## Architecture

*   `config.py`: Directory variables and supported entities/languages constants.
*   `dataset_registry.py`: Manifest of datasets, download sources, and licensing information.
*   `download.py`: Handles automatic downloads of public files and outputs instructions for manual acquisitions.
*   `preprocess.py`: Standardizes raw datasets into a unified JSONL schema, filters duplicates, and creates train/val/test splits.
*   `validate.py`: Validates the split records against strict schema, duplicates, and Unicode constraints.
*   `statistics.py`: Computes language/entity distribution, averages, and outputs a JSON statistics report.

## Running the Pipeline

Execute the complete pipeline end-to-end with the following single command:
```bash
python3 -m dataset_pipeline.run_pipeline
```
