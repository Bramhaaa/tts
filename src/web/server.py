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

    # Direct lookup (handles 0-99 and any explicitly mapped number)
    # Skip direct lookup for scale values so decomposition adds the count prefix (e.g., "एक सौ" not just "सौ")
    scale_values = {100, 1000, 100000, 10000000}
    if num not in scale_values:
        word = _lookup_cardinal_word(num, cardinals_map)
        if word:
            return word

    if num == 0:
        return _lookup_cardinal_word(0, cardinals_map) or "0"

    # Indian scales in descending order: Crore, Lakh, Thousand, Hundred
    scales = [10000000, 100000, 1000, 100]

    parts = []
    remaining = num

    for scale in scales:
        if remaining >= scale:
            count = remaining // scale
            remaining = remaining % scale

            count_word = _decompose_number(count, cardinals_map)
            scale_word = _lookup_cardinal_word(scale, cardinals_map)
            if scale_word is None:
                scale_word = str(scale)

            parts.append(f"{count_word} {scale_word}")

    if remaining > 0:
        rem_word = _lookup_cardinal_word(remaining, cardinals_map)
        if rem_word is None:
            # Fallback to digit-by-digit if a specific number is missing
            rem_word = " ".join(
                _lookup_cardinal_word(int(d), cardinals_map) or d
                for d in str(remaining)
            )
        parts.append(rem_word)

    return " ".join(parts) if parts else str(num)


# Helper: Verbalize a cardinal number using FST or Indian number decomposition fallback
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

    # Python fallback: Indian number system decomposition
    cardinals_map = lang_cfg.get("lexical_primitives", {}).get("cardinals", {})
    cleaned = re.sub(r'[^0-9]', '', text_val)
    if not cleaned:
        return text_val

    return _decompose_number(int(cleaned), cardinals_map)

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
        ordinals_map = lang_cfg.get("lexical_primitives", {}).get("ordinals", {})
        
        # Try int key first, then string key
        num_val = int(integer_part) if integer_part.isdigit() else None
        if num_val is not None and num_val in ordinals_map:
            return str(ordinals_map[num_val])
        if integer_part in ordinals_map:
            return str(ordinals_map[integer_part])
            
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
            # Look up month name from the months dictionary first
            months_map = lang_cfg.get("lexical_primitives", {}).get("months", {})
            month_num = int(month)
            month_word = _lookup_cardinal_word(month_num, months_map)
            if month_word:
                parts.append(month_word)
            else:
                parts.append(verbalize_cardinal(month, fst, lang_cfg))
        if year:
            parts.append(verbalize_cardinal(year, fst, lang_cfg))
            
        return " ".join(parts)
        
    elif entity_class == "TELEPHONE":
        integer_part = attrs.get("integer_part", "")
        words=[]
        for digit in integer_part:
            words.append(verbalize_cardinal(digit,fst,lang_cfg))
        # Verbalize telephone numbers digit-by-digit
        return " ".join(words)

    elif entity_class == "TIME":
        hours = attrs.get("hours")
        minutes = attrs.get("minutes")
        time_map = lang_cfg.get("lexical_primitives", {}).get("time", {})
        
        h_word = verbalize_cardinal(hours, fst, lang_cfg)
        m_word = verbalize_cardinal(minutes, fst, lang_cfg)
    
        hr_unit = time_map.get('hours', '')
        min_unit = time_map.get('minutes', '')
        
        # Build the string dynamically, ignoring empty units
        parts = []
        if h_word: parts.append(h_word)
        if hr_unit: parts.append(hr_unit)
        if m_word: parts.append(m_word)
        if min_unit: parts.append(min_unit)
        
        return " ".join(parts)

        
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

                # Check for time (3 tokens: e.g., "3" + ":" + "15")
                # Check for time (3 tokens: e.g., "3" + ":" + "15")
        if i <= n - 3:
            combined_text = token.text + contextual_tokens[i+1].token.text + contextual_tokens[i+2].token.text
            if combined_text in entities_by_span and entities_by_span[combined_text].entity_class == "TIME":
                entity = entities_by_span[combined_text]
                verbalized = verbalize_entity(entity, fst, lang_cfg)
                
                # Look ahead for a redundant time suffix (e.g., "बजे")
                tokens_to_skip = 3
                time_map = lang_cfg.get("lexical_primitives", {}).get("time", {})
                time_suffixes = time_map.get("suffixes", [])
                
                if i <= n - 4 and contextual_tokens[i+3].token.text in time_suffixes:
                    tokens_to_skip = 4  # Swallow the suffix!
                
                trace.append({
                    "raw": "".join([contextual_tokens[j].token.text for j in range(i, i+tokens_to_skip)]),
                    "normalized": verbalized,
                    "is_nsw": True,
                    "entity_class": entity.entity_class,
                    "attributes": entity.attributes,
                    "features": ct.features,
                    "tokens_involved": [contextual_tokens[j].token.to_dict() for j in range(i, i+tokens_to_skip)]
                })
                normalized_segments.append(verbalized)
                skip_until = i + tokens_to_skip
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

        # Check for ordinal (2 tokens: e.g., "5" + "वां")
        if i <= n - 2:
            combined_text = token.text + contextual_tokens[i+1].token.text
            if combined_text in entities_by_span and entities_by_span[combined_text].entity_class == "ORDINAL":
                # ... existing ordinal logic ...
                normalized_segments.append(verbalized)
                skip_until = i + 2
                matched_multi = True
                continue

        # Check for currency (2 tokens: e.g., "₹" + "500")
        if i <= n - 2:
            combined_text = token.text + contextual_tokens[i+1].token.text
            if combined_text in entities_by_span and entities_by_span[combined_text].entity_class == "CURRENCY":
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
