from __future__ import annotations

import os
import sys
import json
import re
import subprocess
from typing import Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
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

# Helper: Verbalize a single digit or full cardinal string using FST or python fallback
def verbalize_cardinal(text_val: str, fst: Any, lang_cfg: dict) -> str:
    if not text_val:
        return ""
    
    # Try direct FST compose
    try:
        input_fst = pynini.accep(text_val)
        output_fst = pynini.compose(input_fst, fst)
        res = output_fst.string()
        if res:
            return res
    except Exception:
        pass
        
    # Python fallback: digit-by-digit
    cardinals_map = lang_cfg.get("lexical_primitives", {}).get("cardinals", {})
    words = []
    for char in text_val:
        if char.isdigit():
            digit_val = int(char)
            # Find in map
            word = cardinals_map.get(digit_val, cardinals_map.get(str(digit_val), char))
            words.append(str(word))
        else:
            words.append(char)
    return " ".join(words)

# Helper: Verbalize semantic entity
def verbalize_entity(entity: Any, fst: Any, lang_cfg: dict) -> str:
    entity_class = entity.entity_class
    attrs = entity.attributes
    
    if entity_class == "CARDINAL":
        integer_part = attrs.get("integer_part", "")
        fractional_part = attrs.get("fractional_part")
        
        int_word = verbalize_cardinal(integer_part, fst, lang_cfg)
        if fractional_part:
            # Verbalize fractional part digit-by-digit
            frac_word = verbalize_cardinal(fractional_part, fst, lang_cfg)
            # Combine
            return f"{int_word} दशमलव {frac_word}"  # Fallback standard Hindi word for 'point/dot'
        return int_word
        
    elif entity_class == "ORDINAL":
        integer_part = attrs.get("integer_part", "")
        # Look up ordinal primitives first
        ordinals_map = lang_cfg.get("lexical_primitives", {}).get("ordinals", {})
        if integer_part in ordinals_map:
            return ordinals_map[integer_part]
        elif int(integer_part) if integer_part.isdigit() else 0 in ordinals_map:
            return ordinals_map[int(integer_part)]
            
        # Fallback: verbalize number and append default suffix
        num_word = verbalize_cardinal(integer_part, fst, lang_cfg)
        suffix = ordinals_map.get("default_suffix", "")
        return f"{num_word}{suffix}"
        
    elif entity_class == "CURRENCY":
        integer_part = attrs.get("integer_part", "")
        currency_unit = attrs.get("currency_unit", "INR")
        
        # Look up currency name in primitives
        currency_map = lang_cfg.get("lexical_primitives", {}).get("currency", {})
        unit_word = currency_map.get(currency_unit, currency_unit)
        
        num_word = verbalize_cardinal(integer_part, fst, lang_cfg)
        return f"{num_word} {unit_word}"
        
    elif entity_class == "DATE":
        day = attrs.get("day")
        month = attrs.get("month")
        year = attrs.get("year")
        
        parts = []
        if day:
            parts.append(verbalize_cardinal(day, fst, lang_cfg))
        if month:
            parts.append(verbalize_cardinal(month, fst, lang_cfg))
        if year:
            parts.append(verbalize_cardinal(year, fst, lang_cfg))
            
        return " ".join(parts)
        
    elif entity_class == "TELEPHONE":
        integer_part = attrs.get("integer_part", "")
        # Verbalize telephone numbers digit-by-digit
        return verbalize_cardinal(integer_part, fst, lang_cfg)
        
    # Return raw text if not handled
    return entity.raw_source

class NormalizeRequest(BaseModel):
    text: str
    language: str

class SandboxRequest(BaseModel):
    code: str
    test_input: str = ""

@app.get("/api/languages")
def api_languages():
    return get_supported_languages()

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
    
    # 1. Execute FST script in sandbox
    fst, status = SandboxProver.execute_in_sandbox(req.code)
    if fst is None:
        return {
            "success": False,
            "status": status,
            "metrics": {},
            "checks": {},
            "transduction": ""
        }
        
    # 2. Run graph/stability validations
    is_not_empty = SandboxProver.empty_graph_test(fst)
    has_epsilon_cycles = SandboxProver.detect_epsilon_cycles(fst)
    fuzz_ok, fuzz_msg = SandboxProver.fuzz_test(fst)
    
    # 3. Transduce test input if provided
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
            "fuzz_check": fuzz_msg
        },
        "transduction": transduction_result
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
        
    # 1. Tokenize
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize(text)
    
    # 2. Context analysis
    transducer = ContextAnalysisTransducer()
    contextual_tokens = transducer.analyze_context(tokens)
    
    # 3. Classify semantics
    classifier = SemanticContextClassifier()
    entities = classifier.classify_semantics(contextual_tokens)
    
    # Compile verbalizer FST
    compiler = GrammarCompiler()
    try:
        fst = compiler.compile_language(lang)
    except Exception as e:
        fst = None
        
    lang_cfg = load_language_config(lang)
    
    # Build a trace of every token and its normalization
    trace = []
    normalized_segments = []
    
    # Map entities to their starting token index
    # We can reconstruct which tokens were grouped into which entities by matching their raw text spans
    entities_by_span = {}
    for entity in entities:
        # Simple match: find where this entity raw text fits in tokens
        entities_by_span[entity.raw_source] = entity
        
    skip_until = -1
    n = len(contextual_tokens)
    
    for i in range(n):
        if i < skip_until:
            continue
            
        ct = contextual_tokens[i]
        token = ct.token
        
        # Check for multi-token dates (2b: 5 tokens, 2c: 3 tokens)
        matched_multi = False
        
        # 5-token date
        if i <= n - 5:
            combined_text = "".join([contextual_tokens[j].token.text for j in range(i, i+5)])
            if combined_text in entities_by_span and entities_by_span[combined_text].entity_class == "DATE":
                entity = entities_by_span[combined_text]
                verbalized = verbalize_entity(entity, fst, lang_cfg)
                
                trace.append({
                    "raw": combined_text,
                    "normalized": verbalized,
                    "is_nsw": True,
                    "entity_class": entity.entity_class,
                    "attributes": entity.attributes,
                    "features": ct.features,
                    "tokens_involved": [contextual_tokens[j].token.to_dict() for j in range(i, i+5)]
                })
                normalized_segments.append(verbalized)
                skip_until = i + 5
                matched_multi = True
                continue
                
        # 3-token date
        if i <= n - 3:
            combined_text = "".join([contextual_tokens[j].token.text for j in range(i, i+3)])
            if combined_text in entities_by_span and entities_by_span[combined_text].entity_class == "DATE":
                entity = entities_by_span[combined_text]
                verbalized = verbalize_entity(entity, fst, lang_cfg)
                
                trace.append({
                    "raw": combined_text,
                    "normalized": verbalized,
                    "is_nsw": True,
                    "entity_class": entity.entity_class,
                    "attributes": entity.attributes,
                    "features": ct.features,
                    "tokens_involved": [contextual_tokens[j].token.to_dict() for j in range(i, i+3)]
                })
                normalized_segments.append(verbalized)
                skip_until = i + 3
                matched_multi = True
                continue
                
        # Check for ordinal (2 tokens: e.g., "5" + "वां")
        if i <= n - 2:
            combined_text = token.text + contextual_tokens[i+1].token.text
            if combined_text in entities_by_span and entities_by_span[combined_text].entity_class == "ORDINAL":
                entity = entities_by_span[combined_text]
                verbalized = verbalize_entity(entity, fst, lang_cfg)
                
                trace.append({
                    "raw": combined_text,
                    "normalized": verbalized,
                    "is_nsw": True,
                    "entity_class": entity.entity_class,
                    "attributes": entity.attributes,
                    "features": ct.features,
                    "tokens_involved": [contextual_tokens[i].token.to_dict(), contextual_tokens[i+1].token.to_dict()]
                })
                normalized_segments.append(verbalized)
                skip_until = i + 2
                matched_multi = True
                continue
                
        # Single token matching entity
        if token.text in entities_by_span:
            entity = entities_by_span[token.text]
            verbalized = verbalize_entity(entity, fst, lang_cfg)
            
            trace.append({
                "raw": token.text,
                "normalized": verbalized,
                "is_nsw": True,
                "entity_class": entity.entity_class,
                "attributes": entity.attributes,
                "features": ct.features,
                "tokens_involved": [token.to_dict()]
            })
            normalized_segments.append(verbalized)
            continue
            
        # Non-NSW normal token (or punctuation)
        trace.append({
            "raw": token.text,
            "normalized": token.text,
            "is_nsw": False,
            "entity_class": None,
            "attributes": None,
            "features": ct.features,
            "tokens_involved": [token.to_dict()]
        })
        normalized_segments.append(token.text)
        
    # Join with proper spacing (avoid spacing before punctuation if possible)
    final_output = ""
    for segment in normalized_segments:
        # Simple spacing logic
        if not final_output:
            final_output = segment
        elif segment in [".", ",", "!", "?", ";", ":", ")", "]", "}", "वां", "ஆவது"]:
            final_output += segment
        elif final_output[-1] in ["(", "[", "{"]:
            final_output += segment
        else:
            final_output += " " + segment
            
    return {
        "normalized_text": final_output,
        "trace": trace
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
