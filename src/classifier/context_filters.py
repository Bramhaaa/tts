import os
import yaml
from typing import List, Dict, Any
from src.tokenizer.core_tokenizer import Token

class ContextualToken:
    def __init__(self, token: Token, left_context: List[Token], right_context: List[Token], features: Dict[str, Any]):
        self.token = token
        self.left_context = left_context   # Up to 3 tokens to the left (ordered closest first or left-to-right)
        self.right_context = right_context # Up to 3 tokens to the right (ordered left-to-right)
        self.features = features

    def to_dict(self) -> Dict[str, Any]:
        return {
            "token": self.token.to_dict(),
            "left_context": [t.to_dict() for t in self.left_context],
            "right_context": [t.to_dict() for t in self.right_context],
            "features": self.features
        }

    def __repr__(self) -> str:
        return f"ContextualToken({self.token.text!r}, features={self.features})"


class ContextAnalysisTransducer:
    def __init__(self, config_dir: str = None):
        self.config_dir = config_dir or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config")
        self.language_configs = self._load_configs()
        
        # Build trigger sets across all configured languages
        self.currency_symbols = {"₹", "$", "Rs", "Rs.", "USD", "INR"}
        self.currency_words = set()
        self.postpositions = set()
        self.units = {"lakh", "crore", "thousand", "million", "billion"}

        for lang, cfg in self.language_configs.items():
            lex = cfg.get("lexical_primitives", {})
            
            # Currencies
            for val in lex.get("currency", {}).values():
                self.currency_words.add(val.strip())
            for key in lex.get("symbol_map", {}).keys():
                self.currency_symbols.add(key.strip())
                
            # Oblique case triggers
            morph = cfg.get("morphosyntax_paradigms", {})
            for trigger in morph.get("oblique_case_trigger_tokens", []):
                self.postpositions.add(trigger.strip())
                
            # Cardinals / Units
            for val in lex.get("cardinals", {}).values():
                # Add scale words (like হাজার, লক্ষ, কোটি, thousand, lakh, etc.) as unit triggers
                if any(x in val for x in ["लाख", "करोড়", "இலட்சம்", "கோடி", "লক্ষ", "কোটি"]):
                    self.units.add(val.strip())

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

    def analyze_context(self, tokens: List[Token]) -> List[ContextualToken]:
        contextual_tokens = []
        n = len(tokens)
        
        for i in range(n):
            # Left context window: up to 3 tokens to the left
            left_window = tokens[max(0, i - 3):i]
            # Right context window: up to 3 tokens to the right
            right_window = tokens[i + 1:min(n, i + 4)]
            
            # Feature extraction
            features = {
                "has_left_currency_symbol": False,
                "has_right_postposition": False,
                "has_right_unit": False,
                "is_surrounded_by_punctuation": False
            }
            
            # 1. Left currency symbol/word check (looking within left 3 tokens)
            for t in left_window:
                if t.text in self.currency_symbols or t.text in self.currency_words:
                    features["has_left_currency_symbol"] = True
                    break
                    
            # 2. Right postposition check (looking within right 3 tokens)
            for t in right_window:
                if t.text in self.postpositions:
                    features["has_right_postposition"] = True
                    break
                    
            # 3. Right unit check (looking within right 3 tokens)
            for t in right_window:
                if t.text.lower() in self.units or t.text in self.units:
                    features["has_right_unit"] = True
                    break
                    
            # 4. Surrounded by punctuation check (immediate left and right tokens)
            if i > 0 and i < n - 1:
                prev_t = tokens[i - 1]
                next_t = tokens[i + 1]
                # If surrounded by brackets, quotes, or parentheses
                matching_pairs = [("(", ")"), ("[", "]"), ("{", "}"), ("\"", "\""), ("'", "'"), ("“", "”")]
                for open_p, close_p in matching_pairs:
                    if prev_t.text == open_p and next_t.text == close_p:
                        features["is_surrounded_by_punctuation"] = True
                        break
                # Generic punctuation check
                if prev_t.script_type == "PUNCTUATION" and next_t.script_type == "PUNCTUATION":
                    # Simple comma/dot doesn't strictly mean "surrounded by punctuation" in bracket sense,
                    # but quote/bracket pairs do. We have set the common pairs above.
                    pass

            contextual_tokens.append(ContextualToken(
                token=tokens[i],
                left_context=left_window,
                right_context=right_window,
                features=features
            ))
            
        return contextual_tokens
