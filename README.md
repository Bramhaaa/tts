# Indic Multilingual Text Normalization Framework

A Neural-Symbolic Inductive Grammar Framework for Multilingual Text Normalization Across the 22 Scheduled Indian Languages.

## Setup
Ensure you have Conda installed. Run:
```bash
conda activate tts_env
```

## Running Tests
To run unit and integration tests:
```bash
pytest tests/
```

## Run Web UI
Install dependencies and start the FastAPI app:

```bash
python3 -m pip install -e ".[dev]"
python3 -m uvicorn src.web.server:app --host 127.0.0.1 --port 8000 --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).
