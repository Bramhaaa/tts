import pytest
import pynini
import os
import tempfile
from src.compiler.graph_optimizer import GrammarCompiler
from src.compiler.serialization import GrammarSerializer

# All 22 scheduled Indian languages and their expected native cardinal word for '5'
LANGUAGE_EXPECTED_5 = {
    "hi": "पाँच",
    "ta": "ஐந்து",
    "bn": "পাঁচ",
    "as": "পাঁচ",
    "gu": "પાંચ",
    "kn": "ಐದು",
    "mr": "पाच",
    "or": "ପାଞ୍ଚ",
    "pa": "ਪੰਜ",
    "te": "ఐదు",
    "ml": "അഞ്ച്",
    "ur": "پانچ",
    "kok": "पाच",
    "sa": "पञ्च",
    "ne": "पाँच",
    "brx": "पाच",
    "doi": "पाँच",
    "mai": "पाँच",
    "sat": "ᱢᱚᱬᱮ",
    "mni": "ꯃꯉꯥ",
    "kas": "پانژ",
    "sd": "پَنجَ"
}

@pytest.mark.parametrize("lang,expected_word", LANGUAGE_EXPECTED_5.items())
def test_all_languages_compilation(lang, expected_word):
    compiler = GrammarCompiler()
    fst = compiler.compile_language(lang)
    
    assert fst is not None
    # Optimizations check
    assert fst.properties(pynini.I_DETERMINISTIC, True) == pynini.I_DETERMINISTIC
    
    # Test transduction for digit '5'
    input_fst = pynini.accep("5")
    output_fst = pynini.compose(input_fst, fst)
    assert output_fst.string() == expected_word

def test_grammar_serialization():
    compiler = GrammarCompiler()
    fst = compiler.compile_language("hi")
    
    with tempfile.TemporaryDirectory() as tmpdir:
        far_path = os.path.join(tmpdir, "hi_verbalizer.far")
        
        # Serialize
        GrammarSerializer.serialize_to_far(fst, far_path)
        assert os.path.exists(far_path)
        
        # Deserialize
        loaded_fst = GrammarSerializer.deserialize_from_far(far_path)
        assert loaded_fst is not None
        
        # Test loaded FST
        input_fst = pynini.accep("5")
        output_fst = pynini.compose(input_fst, loaded_fst)
        assert output_fst.string() == "पाँच"
