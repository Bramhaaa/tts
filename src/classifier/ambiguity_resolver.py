import re
import json
import os
import unicodedata
import yaml
from typing import List, Dict, Any
from jsonschema import validate
# pyrefly: ignore [missing-import]
from src.tokenizer.core_tokenizer import Token
# pyrefly: ignore [missing-import]
from src.classifier.context_filters import ContextualToken

# The official JSON Schema contract from Page 13 of the PRD,
# resolved with the proposed corrections for the truncations.
SIR_SCHEMA = {
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "IndicSIRSchemaContract",
  "type": "object",
  "properties": {
    "entity_class": {
      "type": "string",
    "enum": ["CARDINAL", "ORDINAL", "DATE", "TIME", "CURRENCY", "MEASURE", "TELEPHONE", "PINCODE"]
    },
    "raw_source": { "type": "string" },
    "attributes": {
      "type": "object",
      "properties": {
        "integer_part": { "type": "string", "pattern": "^[0-9]+$" },
        "fractional_part": { "type": "string", "pattern": "^[0-9]+$" },
        "currency_unit": { "type": "string" },
        "day": { "type": "string", "pattern": "^[0-9]{1,2}$" },
        "month": { "type": "string", "pattern": "^[0-9]{1,2}$" },
        "year": { "type": "string", "pattern": "^[0-9]{4}$" },
        "hours": {
            "type": "string",
            "pattern": "^[0-9]{1,2}$"
        },
        "minutes": {
            "type": "string",
            "pattern": "^[0-9]{1,2}$"
        },
        "morphosyntax_context": {
          "type": "object",
          "properties": {
            "case_marking": { "type": "string", "enum": ["DIRECT", "OBLIQUE", "INSTRUMENTAL"] },
            "gender": { "type": "string", "enum": ["MASCULINE", "FEMININE", "NEUTER"] },
            "number": { "type": "string", "enum": ["SINGULAR", "PLURAL"] }
          },
          "required": ["case_marking"]
        }
      }
    }
  },
  "required": ["entity_class", "raw_source", "attributes"]
}


class SemanticEntity:
    def __init__(self, entity_class: str, raw_source: str, attributes: Dict[str, Any]):
        self.entity_class = entity_class
        self.raw_source = raw_source
        self.attributes = attributes

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entity_class": self.entity_class,
            "raw_source": self.raw_source,
            "attributes": self.attributes
        }

    def __repr__(self) -> str:
        return f"SemanticEntity({self.entity_class!r}, raw_source={self.raw_source!r}, attributes={self.attributes})"


class SIRCollection:
    def __init__(self, entities: List[Dict[str, Any]]):
        self.entities = entities

    def to_json(self) -> str:
        return json.dumps({"entities": self.entities}, ensure_ascii=False)


class SemanticContextClassifier:
    def __init__(self, config_dir: str = None):
        self.config_dir = config_dir or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config")
        self.language_configs = self._load_configs()
        
        # Collect suffix mappings and symbol mappings
        self.ordinal_suffixes = {"st", "nd", "rd", "th"}
        self.symbol_to_currency = {}
        
        for lang, cfg in self.language_configs.items():
            lex = cfg.get("lexical_primitives", {})
            
            # Suffixes
            morph = cfg.get("morphosyntax_paradigms", {})
            ordinals = lex.get("ordinals", {})
            if "default_suffix" in ordinals:
                self.ordinal_suffixes.add(ordinals["default_suffix"].strip())
                
            # Symbol maps
            for sym, cur in lex.get("symbol_map", {}).items():
                self.symbol_to_currency[sym.strip()] = cur.strip()

    @staticmethod
    def _normalize_numeric_text(text: str) -> str:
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

    @staticmethod
    def _digits_only(text: str) -> str:
        return re.sub(r"[^0-9]", "", SemanticContextClassifier._normalize_numeric_text(text))

    def _load_configs(self) -> Dict[str, Any]:
        configs = {}
        lang_dir = os.path.join(self.config_dir, "languages")
        if os.path.exists(lang_dir):
            for file in os.listdir(lang_dir):
                if file.endswith(".yaml") or file.endswith(".yml"):
                    path = os.path.join(lang_dir, file)
                    with open(path, "r", encoding="utf-8") as f:
                        try:
                            cfg = yaml.safe_load(f)
                            if cfg:
                                lang_code = cfg.get("language_code", file.split(".")[0])
                                configs[lang_code] = cfg
                        except Exception:
                            pass
        return configs

    def classify_semantics(self, context_tokens: List[ContextualToken]) -> List[SemanticEntity]:
        entities: List[SemanticEntity] = []
        n = len(context_tokens)
        skip_until = -1
        
        for i in range(n):
            if i < skip_until:
                continue
                
            ct = context_tokens[i]
            token = ct.token
            features = ct.features
            
            # 1. URL pattern
            if token.script_type == "URL":
                continue

            # 2. Date checks
            # 2a. Date formatted inside a single HYPHENATED or NUMERIC token (e.g., "29-06-2026" or "12-05")
            if token.script_type in ["HYPHENATED", "NUMERIC"]:
                normalized_token_text = self._normalize_numeric_text(token.text)
                date_match = re.match(r'^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$', normalized_token_text)
                if date_match:
                    day, month, year = date_match.groups()
                    entities.append(SemanticEntity(
                        entity_class="DATE",
                        raw_source=token.text,
                        attributes={
                            "day": str(int(day)),
                            "month": str(int(month)),
                            "year": str(int(year)),
                            "morphosyntax_context": {
                                "case_marking": "DIRECT"
                            }
                        }
                    ))
                    continue
                    
                date_short_match = re.match(r'^(\d{1,2})[-/](\d{1,2})$', normalized_token_text)
                if date_short_match:
                    day, month = date_short_match.groups()
                    val1 = int(day)
                    val2 = int(month)
                    if (1 <= val1 <= 31) and (1 <= val2 <= 12):
                        entities.append(SemanticEntity(
                            entity_class="DATE",
                            raw_source=token.text,
                            attributes={
                                "day": str(val1),
                                "month": str(val2),
                                "morphosyntax_context": {
                                    "case_marking": "DIRECT"
                                }
                            }
                        ))
                        continue

            # 2b. Date formatted across multiple split tokens (e.g., "29/06/2026" with separate slash tokens)
            if i <= n - 5:
                t1 = context_tokens[i].token
                t2 = context_tokens[i+1].token
                t3 = context_tokens[i+2].token
                t4 = context_tokens[i+3].token
                t5 = context_tokens[i+4].token
                t1_text = self._normalize_numeric_text(t1.text)
                t3_text = self._normalize_numeric_text(t3.text)
                t5_text = self._normalize_numeric_text(t5.text)
                
                if (t1.script_type == "NUMERIC" and t1_text.isdigit() and len(t1_text) <= 2 and
                    t2.script_type == "PUNCTUATION" and t2.text in ["-", "/"] and
                    t3.script_type == "NUMERIC" and t3_text.isdigit() and len(t3_text) <= 2 and
                    t4.script_type == "PUNCTUATION" and t4.text in ["-", "/"] and
                    t5.script_type == "NUMERIC" and t5_text.isdigit() and len(t5_text) == 4):
                    
                    entities.append(SemanticEntity(
                        entity_class="DATE",
                        raw_source=f"{t1.text}{t2.text}{t3.text}{t4.text}{t5.text}",
                        attributes={
                            "day": str(int(t1_text)),
                            "month": str(int(t3_text)),
                            "year": str(int(t5_text)),
                            "morphosyntax_context": {
                                "case_marking": "DIRECT"
                            }
                        }
                    ))
                    skip_until = i + 5
                    continue

            # 2c. Short date across multiple split tokens (e.g., "12/05")
            if i <= n - 3:
                t1 = context_tokens[i].token
                t2 = context_tokens[i+1].token
                t3 = context_tokens[i+2].token
                t1_text = self._normalize_numeric_text(t1.text)
                t3_text = self._normalize_numeric_text(t3.text)
                
                if (t1.script_type == "NUMERIC" and t1_text.isdigit() and len(t1_text) <= 2 and
                    t2.script_type == "PUNCTUATION" and t2.text in ["-", "/"] and
                    t3.script_type == "NUMERIC" and t3_text.isdigit() and len(t3_text) <= 2):
                    
                    val1 = int(t1_text)
                    val2 = int(t3_text)
                    if (1 <= val1 <= 31) and (1 <= val2 <= 12):
                        entities.append(SemanticEntity(
                            entity_class="DATE",
                            raw_source=f"{t1.text}{t2.text}{t3.text}",
                            attributes={
                                "day": str(val1),
                                "month": str(val2),
                                "morphosyntax_context": {
                                    "case_marking": "DIRECT"
                                }
                            }
                        ))
                        skip_until = i + 3
                        continue

            # 2d. Time across multiple split tokens (e.g., "3:15")
            if i <= n - 3:
                t1 = context_tokens[i].token
                t2 = context_tokens[i + 1].token
                t3 = context_tokens[i + 2].token
                t1_text = self._normalize_numeric_text(t1.text)
                t3_text = self._normalize_numeric_text(t3.text)

                if (
                    t1.script_type == "NUMERIC"
                    and t1_text.isdigit()
                    and t2.script_type == "PUNCTUATION"
                    and t2.text == ":"
                    and t3.script_type == "NUMERIC"
                    and t3_text.isdigit()
                ):
                    hours = int(t1_text)
                    minutes = int(t3_text)

                    # Optional validation
                    if 0 <= hours <= 23 and 0 <= minutes <= 59:
                        entities.append(
                            SemanticEntity(
                                entity_class="TIME",
                                raw_source=f"{t1.text}:{t3.text}",
                                attributes={
                                    "hours": str(hours),
                                    "minutes": str(minutes),
                                    "morphosyntax_context": {
                                        "case_marking": "DIRECT"
                                    },
                                },
                            )
                        )
                        skip_until = i + 3
                        continue

            # 3. Single Numeric tokens
            if token.script_type == "NUMERIC":
                raw_text = token.text
                normalized_raw_text = self._normalize_numeric_text(raw_text)
                
                # Check for ordinal suffix following this numeric token (e.g., "5" + "वां")
                is_ordinal = False
                ordinal_raw = raw_text
                if i < n - 1:
                    next_ct = context_tokens[i + 1]
                    if next_ct.token.text in self.ordinal_suffixes:
                        is_ordinal = True
                        ordinal_raw += next_ct.token.text
                        skip_until = i + 2
                
                # Case marking detection based on right postposition
                case_marking = "OBLIQUE" if features["has_right_postposition"] else "DIRECT"

                nearby_text = " ".join(
                    context_token.text.lower()
                    for context_token in (ct.left_context + ct.right_context)
                )
                rank_context = any(
                    marker in nearby_text
                    for marker in ("rank", "position", "place", "स्थान", "क्रमांक", "क्रम", "रैंक")
                )
                
                # 3a. Ordinal Entity
                if is_ordinal or rank_context:
                    integer_part = self._digits_only(raw_text)
                    entities.append(SemanticEntity(
                        entity_class="ORDINAL",
                        raw_source=ordinal_raw if is_ordinal else raw_text,
                        attributes={
                            "integer_part": integer_part,
                            "morphosyntax_context": {
                                "case_marking": case_marking
                            }
                        }
                    ))
                    continue
                
                # 3b. Currency Entity
                if features["has_left_currency_symbol"]:
                    # Try to find symbol
                    currency_unit = "INR" # default fallback
                    raw_symbol =""
                    for t in ct.left_context:
                        if t.text in self.symbol_to_currency:
                            currency_unit = self.symbol_to_currency[t.text]
                            raw_symbol=t.text
                            break
                    
                    parts = normalized_raw_text.split('.')
                    integer_part = re.sub(r'[^0-9]', '', parts[0])
                    fractional_part = re.sub(r'[^0-9]', '', parts[1]) if len(parts) > 1 else None
                    
                    attrs = {
                        "integer_part": integer_part,
                        "currency_unit": currency_unit,
                        "morphosyntax_context": {
                            "case_marking": case_marking
                        }
                    }
                    if fractional_part:
                        attrs["fractional_part"] = fractional_part
                        
                    entities.append(SemanticEntity(
                        entity_class="CURRENCY",
                        raw_source=raw_symbol+raw_text,
                        attributes=attrs
                    ))
                    continue
                
                # 3c. Date Year Entity (Ambiguity resolution like "2026")
                is_year_ambiguity = False
                if len(normalized_raw_text) == 4 and normalized_raw_text.isdigit() and (1000 <= int(normalized_raw_text) <= 2999):
                    if features["has_right_postposition"] or features["is_surrounded_by_punctuation"]:
                        is_year_ambiguity = True
                    else:
                        left_texts = [t.text for t in ct.left_context]
                        if any(w in left_texts for w in ["वर्ष", "साल", "year"]):
                            is_year_ambiguity = True
                            
                if is_year_ambiguity:
                    entities.append(SemanticEntity(
                        entity_class="DATE",
                        raw_source=raw_text,
                        attributes={
                            "year": normalized_raw_text,
                            "morphosyntax_context": {
                                "case_marking": case_marking
                            }
                        }
                    ))
                    continue

                # 3d. Telephone Entity
                cleaned_numeric = re.sub(r'[^0-9]', '', normalized_raw_text)
                if len(cleaned_numeric) == 6 and cleaned_numeric[0] != "0":
                    entities.append(SemanticEntity(
                        entity_class="PINCODE",
                        raw_source=raw_text,
                        attributes={
                            "integer_part": cleaned_numeric,
                            "morphosyntax_context": {
                                "case_marking": case_marking
                            }
                        }
                    ))
                    continue

                if len(cleaned_numeric) == 10:
                    entities.append(SemanticEntity(
                        entity_class="TELEPHONE",
                        raw_source=raw_text,
                        attributes={
                            "integer_part": cleaned_numeric,
                            "morphosyntax_context": {
                                "case_marking": case_marking
                            }
                        }
                    ))
                    continue

                # 3e. Standard Cardinal Entity
                parts = normalized_raw_text.split('.')
                integer_part = re.sub(r'[^0-9]', '', parts[0])
                fractional_part = re.sub(r'[^0-9]', '', parts[1]) if len(parts) > 1 else None
                
                attrs = {
                    "integer_part": integer_part,
                    "morphosyntax_context": {
                        "case_marking": case_marking
                    }
                }
                if fractional_part:
                    attrs["fractional_part"] = fractional_part
                    
                entities.append(SemanticEntity(
                    entity_class="CARDINAL",
                    raw_source=raw_text,
                    attributes=attrs
                ))
                continue
                
        return entities


class SIRTransformer:
    @staticmethod
    def transform_to_sir(entities: List[SemanticEntity]) -> SIRCollection:
        serialized_entities = []
        for entity in entities:
            entity_dict = entity.to_dict()
            # Perform validation against the schema contract
            validate(instance=entity_dict, schema=SIR_SCHEMA)
            serialized_entities.append(entity_dict)
        return SIRCollection(serialized_entities)
