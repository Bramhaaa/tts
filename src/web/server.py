from __future__ import annotations

import os
import sys
import json
import re
import subprocess
import unicodedata
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
try:
    import pynini
    PYNINI_IMPORT_ERROR = None
except ModuleNotFoundError as exc:
    pynini = None
    PYNINI_IMPORT_ERROR = str(exc)

# Ensure project root is in the path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

app = FastAPI(title="Indic Multilingual Text Normalization Framework API")
INDUCED_FSTS: dict[str, Any] = {}

# Mount static files directory
static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(static_dir, exist_ok=True)

# Helper: Load all language details
def get_supported_languages():
    languages = []
    config_dir = os.path.join(project_root, "config")
    lang_dir = os.path.join(config_dir, "languages")
    if os.path.exists(lang_dir):
        for file in os.listdir(lang_dir):
            if file.endswith(".yaml") or file.endswith(".yml"):
                # Load language details
                import yaml
                try:
                    with open(os.path.join(lang_dir, file), "r", encoding="utf-8") as f:
                        cfg = yaml.safe_load(f)
                        if cfg:
                            languages.append({
                                "code": cfg.get("language_code"),
                                "country": cfg.get("country_code"),
                                "script": cfg.get("associated_script"),
                                "name": file.split("_")[0].capitalize(),
                                "file": file
                            })
                except Exception:
                    pass
    # Sort by name
    languages.sort(key=lambda x: x["name"])
    return languages

# Helper: Load full configuration for a language
def load_language_config(lang_code):
    config_dir = os.path.join(project_root, "config")
    lang_dir = os.path.join(config_dir, "languages")
    import yaml
    for file in os.listdir(lang_dir):
        if file.startswith(lang_code + "_") and (file.endswith(".yaml") or file.endswith(".yml")):
            with open(os.path.join(lang_dir, file), "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
    return {}

# Helper: Normalize Unicode digits to ASCII digits while preserving separators.
def normalize_numeric_text(text: str) -> str:
    normalized_chars = []
    for char in text:
        if char == "\u066B":
            normalized_chars.append(".")
            continue
        if char == "\u066C":
            normalized_chars.append(",")
            continue
        if char.isdigit():
            try:
                normalized_chars.append(str(unicodedata.digit(char)))
            except (TypeError, ValueError):
                try:
                    normalized_chars.append(str(int(char)))
                except (TypeError, ValueError):
                    normalized_chars.append(char)
        else:
            normalized_chars.append(char)
    return "".join(normalized_chars)


# Helper: Look up a number word in a map (tries both int and str keys)
def _lookup_cardinal_word(num: int, num_map: dict) -> str:
    if num in num_map:
        return str(num_map[num])
    if str(num) in num_map:
        return str(num_map[str(num)])
    return None


# Helper: Decompose a number into words using the Indian number system
def _decompose_number(num: int, cardinals_map: dict) -> str:
    if num < 0:
        return str(num)

    scale_values = {100, 1000, 100000, 10000000}
    if num not in scale_values:
        word = _lookup_cardinal_word(num, cardinals_map)
        if word:
            return word

    if num == 0:
        return _lookup_cardinal_word(0, cardinals_map) or "0"

    scales = [10000000, 100000, 1000, 100]
    parts = []
    remaining = num

    for scale in scales:
        if remaining >= scale:
            count = remaining // scale
            remaining = remaining % scale

            count_word = _decompose_number(count, cardinals_map)
            scale_word = _lookup_cardinal_word(scale, cardinals_map) or str(scale)
            parts.append(f"{count_word} {scale_word}")

    if remaining > 0:
        rem_word = _lookup_cardinal_word(remaining, cardinals_map)
        if rem_word is None:
            rem_word = " ".join(_lookup_cardinal_word(int(d), cardinals_map) or d for d in str(remaining))
        parts.append(rem_word)

    return " ".join(parts) if parts else str(num)


def verbalize_cardinal(text_val: str, fst: Any, lang_cfg: dict) -> str:
    if not text_val:
        return ""

    normalized_text_val = normalize_numeric_text(text_val)

    try:
        input_fst = pynini.accep(normalized_text_val)
        output_fst = pynini.compose(input_fst, fst)
        res = output_fst.string()
        if res:
            return res
    except Exception:
        pass

    cardinals_map = lang_cfg.get("lexical_primitives", {}).get("cardinals", {})
    cleaned = re.sub(r"[^0-9]", "", normalized_text_val)
    if not cleaned:
        return text_val

    return _decompose_number(int(cleaned), cardinals_map)


def verbalize_entity(entity: Any, fst: Any, lang_cfg: dict) -> str:
    entity_class = entity.entity_class
    attrs = entity.attributes

    if entity_class == "CARDINAL":
        integer_part = attrs.get("integer_part", "")
        fractional_part = attrs.get("fractional_part")

        int_word = verbalize_cardinal(integer_part, fst, lang_cfg)
        if fractional_part:
            frac_word = verbalize_cardinal(fractional_part, fst, lang_cfg)
            return f"{int_word} दशमलव {frac_word}"
        return int_word

    if entity_class == "ORDINAL":
        integer_part = attrs.get("integer_part", "")
        ordinals_map = lang_cfg.get("lexical_primitives", {}).get("ordinals", {})

        if integer_part in ordinals_map:
            return str(ordinals_map[integer_part])
        if integer_part.isdigit() and int(integer_part) in ordinals_map:
            return str(ordinals_map[int(integer_part)])

        num_word = verbalize_cardinal(integer_part, fst, lang_cfg)
        suffix = ordinals_map.get("default_suffix", "")
        return f"{num_word}{suffix}"

    if entity_class == "CURRENCY":
        integer_part = attrs.get("integer_part", "")
        currency_unit = attrs.get("currency_unit", "INR")
        fractional_part = attrs.get("fractional_part")

        currency_map = lang_cfg.get("lexical_primitives", {}).get("currency", {})
        unit_word = currency_map.get(currency_unit, currency_unit)

        num_word = verbalize_cardinal(integer_part, fst, lang_cfg)
        if fractional_part:
            frac_word = verbalize_cardinal(fractional_part, fst, lang_cfg)
            return f"{num_word} {unit_word} {frac_word}"
        return f"{num_word} {unit_word}"

    if entity_class == "DATE":
        day = attrs.get("day")
        month = attrs.get("month")
        year = attrs.get("year")

        parts = []
        if day:
            parts.append(verbalize_cardinal(day, fst, lang_cfg))
        if month:
            months_map = lang_cfg.get("lexical_primitives", {}).get("months", {})
            month_num = int(month)
            month_word = _lookup_cardinal_word(month_num, months_map)
            parts.append(month_word or verbalize_cardinal(month, fst, lang_cfg))
        if year:
            parts.append(verbalize_cardinal(year, fst, lang_cfg))
        return " ".join(parts)

    if entity_class == "TELEPHONE":
        integer_part = attrs.get("integer_part", "")
        return " ".join(verbalize_cardinal(digit, fst, lang_cfg) for digit in integer_part)

    if entity_class == "PINCODE":
        integer_part = attrs.get("integer_part", "")
        return " ".join(verbalize_cardinal(digit, fst, lang_cfg) for digit in integer_part)

    if entity_class == "TIME":
        hours = attrs.get("hours", "")
        minutes = attrs.get("minutes", "")
        time_map = lang_cfg.get("lexical_primitives", {}).get("time", {})

        parts = []
        if hours:
            parts.append(verbalize_cardinal(hours, fst, lang_cfg))
            hour_unit = time_map.get("hours")
            if hour_unit:
                parts.append(hour_unit)
        if minutes:
            parts.append(verbalize_cardinal(minutes, fst, lang_cfg))
            minute_unit = time_map.get("minutes")
            if minute_unit:
                parts.append(minute_unit)
        return " ".join(parts)

    return entity.raw_source


class NormalizeRequest(BaseModel):
    text: str
    language: str


class SandboxRequest(BaseModel):
    code: str
    test_input: str = ""


class InductionExample(BaseModel):
    input: str
    context: str = ""
    expected: str


class InduceGrammarRequest(BaseModel):
    language: str
    language_family: str = ""
    constraints: str = ""
    examples: list[InductionExample] = Field(default_factory=list)


@app.get("/api/languages")
def api_languages():
    return get_supported_languages()


@app.get("/api/llm/status")
def api_llm_status():
    from src.induction.llm_client import LLMInductionClient

    client = LLMInductionClient()
    return {
        "ollama_available": client.available,
        "model": client.model_name,
        "fallback_available": True,
    }


@app.post("/api/induce")
def api_induce(req: InduceGrammarRequest):
    from src.induction.llm_client import LLMInductionClient

    if pynini is None:
        raise HTTPException(
            status_code=503,
            detail=f"pynini is required to validate induced grammars ({PYNINI_IMPORT_ERROR}).",
        )

    from src.induction.sandbox_prover import SandboxProver

    lang_cfg = load_language_config(req.language)
    if not lang_cfg:
        raise HTTPException(status_code=404, detail=f"Unknown language: {req.language}")

    cardinals = lang_cfg.get("lexical_primitives", {}).get("cardinals", {})
    examples = req.examples
    if not examples:
        currency_request = any(
            marker in req.constraints.lower()
            for marker in ("currency", "rupee", "inr", "ரூபாய்")
        )
        if currency_request:
            examples = [
                InductionExample(
                    input=str(number),
                    context="currency amount; verbalize the number only, append the currency unit outside the FST",
                    expected=f'pynini.string_map([("{number}", "{word}")])',
                )
                for number, word in ((5, cardinals.get(5)), (100, cardinals.get(100)),
                                     (1000, cardinals.get(1000)), (100000, cardinals.get(100000)),
                                     (10000000, cardinals.get(10000000)))
                if word is not None
            ]
        examples = [
            InductionExample(
                input=str(number),
                context="cardinal number",
                expected=f'pynini.string_map([("{number}", "{word}")])',
            )
            for number, word in list(cardinals.items())[:10]
        ] if not examples else examples
    if not examples:
        raise HTTPException(status_code=422, detail="No induction examples are available for this language.")

    client = LLMInductionClient()
    code = client.induce_grammar(
        req.language,
        req.language_family or lang_cfg.get("language_family", ""),
        req.constraints,
        [example.model_dump() for example in examples],
    )
    llm_code = code
    if client.last_source == "ollama":
        expected_outputs = {
            str(example.input): re.search(r'\(\"[^\"]+\",\s*\"([^\"]+)\"\)', example.expected).group(1)
            for example in examples
            if re.search(r'\(\"[^\"]+\",\s*\"([^\"]+)\"\)', example.expected)
        }
        if expected_outputs and any(output not in code for output in expected_outputs.values()):
            code = client._generate_fallback(req.language, [example.model_dump() for example in examples])
            client.last_source = "ollama_assisted"
            quality_note = "Ollama output failed the language-quality check; canonical configuration was used."
        else:
            quality_note = "Ollama output passed the language-quality check."
    else:
        quality_note = "Deterministic configuration was used because Ollama was unavailable."
    fst, status = SandboxProver.execute_in_sandbox(code)
    if fst is None:
        if client.last_source == "ollama":
            code = client._generate_fallback(req.language, [example.model_dump() for example in examples])
            fst, status = SandboxProver.execute_in_sandbox(code)
            client.last_source = "ollama_assisted"
            quality_note = "Ollama output was not executable; canonical configuration was used."
        if fst is None:
            return {"success": False, "source": client.last_source, "code": code, "status": status}

    empty = SandboxProver.empty_graph_test(fst)
    cycles = SandboxProver.detect_epsilon_cycles(fst)
    fuzz_ok, fuzz_status = SandboxProver.fuzz_test(fst)
    success = empty and not cycles and fuzz_ok
    if not success and client.last_source == "ollama":
        code = client._generate_fallback(req.language, [example.model_dump() for example in examples])
        fst, status = SandboxProver.execute_in_sandbox(code)
        if fst is not None:
            empty = SandboxProver.empty_graph_test(fst)
            cycles = SandboxProver.detect_epsilon_cycles(fst)
            fuzz_ok, fuzz_status = SandboxProver.fuzz_test(fst)
            success = empty and not cycles and fuzz_ok
            client.last_source = "ollama_assisted"
            quality_note = "Ollama output failed validation; canonical configuration was used."
    if success:
        INDUCED_FSTS[req.language] = fst
    return {
        "success": success,
        "source": client.last_source,
        "model": client.model_name,
        "code": code,
        "llm_code": llm_code if llm_code != code else None,
        "status": "Validated" if success else "Validation failed",
        "activated": success,
        "quality_note": quality_note,
        "validation": {
            "empty_graph": empty,
            "epsilon_cycles": cycles,
            "fuzz": fuzz_status,
            "num_states": fst.num_states(),
        },
    }


@app.post("/api/sandbox")
def api_sandbox(req: SandboxRequest):
    if pynini is None:
        return {
            "success": False,
            "status": f"pynini is not installed in this environment ({PYNINI_IMPORT_ERROR}).",
            "metrics": {},
            "checks": {},
            "transduction": ""
        }

    from src.induction.sandbox_prover import SandboxProver

    fst, status = SandboxProver.execute_in_sandbox(req.code)
    if fst is None:
        return {
            "success": False,
            "status": status,
            "metrics": {},
            "checks": {},
            "transduction": ""
        }

    is_not_empty = SandboxProver.empty_graph_test(fst)
    has_epsilon_cycles = SandboxProver.detect_epsilon_cycles(fst)
    _, fuzz_msg = SandboxProver.fuzz_test(fst)

    transduction_result = ""
    if req.test_input:
        try:
            input_fst = pynini.accep(req.test_input)
            output_fst = pynini.compose(input_fst, fst)
            transduction_result = output_fst.string()
            if not transduction_result:
                transduction_result = "[Empty String Composition]"
        except Exception as e:
            transduction_result = f"Transduction failed: {str(e)}"

    return {
        "success": True,
        "status": status,
        "metrics": {
            "num_states": fst.num_states(),
            "start_state": fst.start(),
        },
        "checks": {
            "empty_graph_check": "PASSED" if is_not_empty else "FAILED (Graph is empty or start state invalid)",
            "epsilon_cycle_check": "FAILED (Infinite epsilon loop detected!)" if has_epsilon_cycles else "PASSED (No epsilon loops)",
            "fuzz_check": fuzz_msg,
        },
        "transduction": transduction_result,
    }


@app.post("/api/normalize")
def api_normalize(req: NormalizeRequest):
    text = req.text
    lang = req.language

    if not text:
        return {"normalized_text": "", "trace": []}

    if pynini is None:
        raise HTTPException(
            status_code=503,
            detail=f"pynini is not installed in this environment ({PYNINI_IMPORT_ERROR})."
        )

    from src.tokenizer.core_tokenizer import MultiScriptTokenizer
    from src.classifier.context_filters import ContextAnalysisTransducer
    from src.classifier.ambiguity_resolver import SemanticContextClassifier
    from src.compiler.graph_optimizer import GrammarCompiler

    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize(text)

    transducer = ContextAnalysisTransducer()
    contextual_tokens = transducer.analyze_context(tokens)

    classifier = SemanticContextClassifier()
    entities = classifier.classify_semantics(contextual_tokens)

    compiler = GrammarCompiler()
    fst = INDUCED_FSTS.get(lang)
    if fst is None:
        try:
            fst = compiler.compile_language(lang)
        except Exception:
            fst = None

    lang_cfg = load_language_config(lang)

    trace = []
    normalized_segments = []
    entity_index = 0
    skip_until = -1
    n = len(contextual_tokens)

    def combined_text(start_index: int, span_length: int) -> str:
        return "".join(contextual_tokens[j].token.text for j in range(start_index, start_index + span_length))

    def match_entity_span(start_index: int, entity: Any) -> int:
        entity_source = entity.raw_source.replace(" ", "")
        remaining = n - start_index
        candidate_lengths = {
            "DATE": (5, 3, 1),
            "TIME": (3, 1),
            "ORDINAL": (2, 1),
            "CURRENCY": (2, 1),
        }.get(entity.entity_class, (1,))

        for span_length in candidate_lengths:
            if remaining >= span_length and combined_text(start_index, span_length) == entity_source:
                return span_length
        return 0

    for i in range(n):
        if i < skip_until:
            continue

        ct = contextual_tokens[i]
        token = ct.token
        current_entity = entities[entity_index] if entity_index < len(entities) else None

        if current_entity is not None:
            span_length = match_entity_span(i, current_entity)
            if span_length > 0:
                raw_text = combined_text(i, span_length)
                verbalized = verbalize_entity(current_entity, fst, lang_cfg)

                trace.append({
                    "raw": raw_text,
                    "normalized": verbalized,
                    "is_nsw": True,
                    "entity_class": current_entity.entity_class,
                    "attributes": current_entity.attributes,
                    "features": ct.features,
                    "tokens_involved": [contextual_tokens[j].token.to_dict() for j in range(i, i + span_length)],
                })
                normalized_segments.append(verbalized)
                skip_until = i + span_length
                entity_index += 1
                continue

        trace.append({
            "raw": token.text,
            "normalized": token.text,
            "is_nsw": False,
            "entity_class": None,
            "attributes": None,
            "features": ct.features,
            "tokens_involved": [token.to_dict()],
        })
        normalized_segments.append(token.text)

    final_output = ""
    for segment in normalized_segments:
        if not final_output:
            final_output = segment
        elif segment in [".", ",", "!", "?", "؟", "،", "؛", "।", "॥", ";", ":", ")", "]", "}", "वां", "ஆவது"]:
            final_output += segment
        elif final_output[-1] in ["(", "[", "{"]:
            final_output += segment
        else:
            final_output += " " + segment

    return {
        "normalized_text": final_output,
        "trace": trace,
    }


@app.post("/api/run-tests")
def api_run_tests():
    # Run pytest synchronously to capture output
    try:
        # Execute pytest in the workspace env
        # Note: We run it using the direct pytest script inside conda env if possible, or just python -m pytest
        cmd = [os.path.join(sys.prefix, "bin", "pytest"), "tests/", "-v"]
        if not os.path.exists(cmd[0]):
            cmd = ["pytest", "tests/", "-v"]
            
        res = subprocess.run(
            cmd,
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        # Parse pytest summary from stdout/stderr output
        passed = 0
        failed = 0
        combined_output = f"{res.stdout}\n{res.stderr}"
        passed_match = re.search(r"(\d+)\s+passed", combined_output)
        failed_match = re.search(r"(\d+)\s+failed", combined_output)
        if passed_match:
            passed = int(passed_match.group(1))
        if failed_match:
            failed = int(failed_match.group(1))
            
        return {
            "stdout": res.stdout,
            "stderr": res.stderr,
            "returncode": res.returncode,
            "passed": passed,
            "failed": failed,
            "success": res.returncode == 0
        }
    except subprocess.TimeoutExpired:
        return {
            "stdout": "Execution timed out (30 seconds limit reached).",
            "stderr": "",
            "returncode": -1,
            "passed": 0,
            "failed": 0,
            "success": False
        }
    except Exception as e:
        return {
            "stdout": f"Failed to run test suite: {str(e)}",
            "stderr": "",
            "returncode": -1,
            "passed": 0,
            "failed": 0,
            "success": False
        }

@app.get("/api/stats")
def api_stats():
    stats_path = os.path.join(project_root, "datasets", "dataset_statistics.json")
    if os.path.exists(stats_path):
        with open(stats_path, "r", encoding="utf-8") as f:
            return json.load(f)
    raise HTTPException(status_code=404, detail="Dataset statistics file not found.")

# Serve the static front-end page directly on root route
@app.get("/", response_class=HTMLResponse)
def serve_index():
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h3>Static Frontend assets not found. Create index.html.</h3>")

# Mount StaticFiles last to prevent overriding explicit API routes
app.mount("/static", StaticFiles(directory=static_dir), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)
