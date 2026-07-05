import pynini
from pynini.lib import pynutil
import os
import yaml
from typing import Dict, Any

class DynamicNumericalGrammar:
    def __init__(self, lang_code: str, config_dir: str = None):
        self.lang_code = lang_code
        self.config_dir = config_dir or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config")
        
        # Load configs
        self.lang_config = self._load_lang_config()
        self.family_config = self._load_family_config()
        
        # Extract lexical mapping primitives
        lex = self.lang_config.get("lexical_primitives", {})
        self.cardinals = lex.get("cardinals", {})
        self.ordinals = lex.get("ordinals", {})

    def _load_lang_config(self) -> Dict[str, Any]:
        lang_dir = os.path.join(self.config_dir, "languages")
        if not os.path.exists(lang_dir):
            raise FileNotFoundError(f"Languages configuration directory not found at {lang_dir}")
            
        for file in os.listdir(lang_dir):
            # Matches hi_IN.yaml, ta_IN.yaml, etc.
            if file.startswith(self.lang_code + "_") and (file.endswith(".yaml") or file.endswith(".yml")):
                with open(os.path.join(lang_dir, file), "r", encoding="utf-8") as f:
                    return yaml.safe_load(f) or {}
        raise FileNotFoundError(f"Language configuration file for '{self.lang_code}' not found in {lang_dir}.")

    def _load_family_config(self) -> Dict[str, Any]:
        # Maps languages to their linguistic family YAML settings
        family_map = {
            "ta": "dravidian.yaml", "te": "dravidian.yaml", "kn": "dravidian.yaml", "ml": "dravidian.yaml",
            "sat": "austroasiatic.yaml",
            "brx": "tibeto_burman.yaml", "mni": "tibeto_burman.yaml"
        }
        family_file = family_map.get(self.lang_code, "indo_aryan.yaml")
        path = os.path.join(self.config_dir, "families", family_file)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {}

    def compile_verbalizer(self) -> pynini.Fst:
        mapping_pairs = []
        for digit, word in self.cardinals.items():
            mapping_pairs.append((str(digit), word.strip()))
            
        if not mapping_pairs:
            raise ValueError(f"No cardinal mapping primitives found for language '{self.lang_code}'.")
            
        # Build raw transducer mapping digits to words
        transducer = pynini.string_map(mapping_pairs)
        
        # Optimization Pipeline States (Page 13):
        # 1. Determinization
        transducer = pynini.determinize(transducer)
        # 2. Minimization
        transducer.minimize()
        # 3. Arc Sorting
        pynini.arcsort(transducer, sort_type="ilabel")
        
        return transducer


class GrammarCompiler:
    def __init__(self, config_dir: str = None):
        self.config_dir = config_dir

    def compile_language(self, lang: str) -> pynini.Fst:
        grammar = DynamicNumericalGrammar(lang_code=lang, config_dir=self.config_dir)
        return grammar.compile_verbalizer()
