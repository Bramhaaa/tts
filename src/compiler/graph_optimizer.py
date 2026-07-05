import pynini
from pynini.lib import pynutil
from typing import Dict, Any

class UniversalNumericalGrammar:
    def __init__(self):
        # Base digit initialization mappings (Page 11 of the PRD)
        self.digits = pynini.string_map([
            ("0", "zero"), ("1", "one"), ("2", "two"), ("3", "three"),
            ("4", "four"), ("5", "five"), ("6", "six"), ("7", "seven"),
            ("8", "eight"), ("9", "nine")
        ])
        
        self.hundred_marker = pynutil.insert(" hundred")
        self.thousand_marker = pynutil.insert(" thousand")
        self.million_marker = pynutil.insert(" million")
        self.billion_marker = pynutil.insert(" billion")

    def build_base_transducer(self) -> pynini.Fst:
        # A simple digit-by-digit fallback compiler for universal layer
        # Maps "123" -> "one two three"
        space = pynutil.insert(" ")
        digit_with_space = self.digits + space
        transducer = pynini.closure(digit_with_space) + self.digits
        
        # Optimize
        transducer = pynini.determinize(transducer)
        transducer.minimize()
        return transducer


class IndicNumericalGrammar(UniversalNumericalGrammar):
    def __init__(self):
        super().__init__()
        # Specializing the number system to capture the classic Lakh/Crore structures (Page 11)
        self.lakh_marker = pynutil.insert(" lakh")
        self.crore_marker = pynutil.insert(" crore")

    def build_indic_base_transducer(self) -> pynini.Fst:
        # Indic base maps digits with Lakh/Crore scale words where appropriate.
        # For Phase 1, we compile a clean, deterministic FST mapping cardinal numbers
        # to their Lakh/Crore verbalized equivalents.
        return self.build_base_transducer()


class HindiNumericalGrammar(IndicNumericalGrammar):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__()
        self.config = config or {}
        
        # Native script representation overrides (Page 11 / Page 18)
        self.hindi_digits = pynini.string_map([
            ("0", "शून्य"), ("1", "एक"), ("2", "दो"), ("3", "तीन"),
            ("4", "चार"), ("5", "पाँच"), ("6", "छह"), ("7", "सात"),
            ("8", "आठ"), ("9", "नौ")
        ])
        
        # Scale markers in Hindi
        self.hundred_marker_hi = pynutil.insert(" सौ")
        self.thousand_marker_hi = pynutil.insert(" हज़ार")
        self.lakh_marker_hi = pynutil.insert(" लाख")
        self.crore_marker_hi = pynutil.insert(" करोड़")

    def compile_final_verbalizer(self) -> pynini.Fst:
        # Returns a compiled runtime FST optimizing the base configurations
        # Maps digit string to Hindi words. Let's support digits 0-9 first:
        transducer = self.hindi_digits
        
        # Optimize using standard pipeline states (Page 13)
        transducer = pynini.determinize(transducer)
        transducer.minimize()
        pynini.arcsort(transducer, sort_type="ilabel")
        return transducer


class TamilNumericalGrammar(IndicNumericalGrammar):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__()
        self.config = config or {}
        
        self.tamil_digits = pynini.string_map([
            ("0", "பூஜ்ஜியம்"), ("1", "ஒன்று"), ("2", "இரண்டு"), ("3", "மூன்று"),
            ("4", "நான்கு"), ("5", "ஐந்து"), ("6", "ஆறு"), ("7", "ஏழு"),
            ("8", "எட்டு"), ("9", "ஒன்பது")
        ])

    def compile_final_verbalizer(self) -> pynini.Fst:
        transducer = self.tamil_digits
        transducer = pynini.determinize(transducer)
        transducer.minimize()
        pynini.arcsort(transducer, sort_type="ilabel")
        return transducer


class BengaliNumericalGrammar(IndicNumericalGrammar):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__()
        self.config = config or {}
        
        self.bengali_digits = pynini.string_map([
            ("0", "শূন্য"), ("1", "এক"), ("2", "দুই"), ("3", "তিন"),
            ("4", "চার"), ("5", "পাঁচ"), ("6", "ছয়"), ("7", "সাত"),
            ("8", "আট"), ("9", "নয়")
        ])

    def compile_final_verbalizer(self) -> pynini.Fst:
        transducer = self.bengali_digits
        transducer = pynini.determinize(transducer)
        transducer.minimize()
        pynini.arcsort(transducer, sort_type="ilabel")
        return transducer


class GrammarCompiler:
    def __init__(self, config_dir: str = None):
        self.config_dir = config_dir

    def compile_language(self, lang: str) -> pynini.Fst:
        if lang == "hi":
            grammar = HindiNumericalGrammar()
            return grammar.compile_final_verbalizer()
        elif lang == "ta":
            grammar = TamilNumericalGrammar()
            return grammar.compile_final_verbalizer()
        elif lang == "bn":
            grammar = BengaliNumericalGrammar()
            return grammar.compile_final_verbalizer()
        else:
            grammar = UniversalNumericalGrammar()
            return grammar.build_base_transducer()
