import pytest
import pynini
import os
import tempfile
from src.compiler.graph_optimizer import GrammarCompiler
from src.compiler.serialization import GrammarSerializer

def test_hindi_compilation():
    compiler = GrammarCompiler()
    fst = compiler.compile_language("hi")
    
    assert fst is not None
    # Compile-time optimizations check
    assert fst.properties(pynini.I_DETERMINISTIC, True) == pynini.I_DETERMINISTIC
    
    # Test transduction for digit '5' -> 'पाँच'
    input_fst = pynini.accep("5")
    output_fst = pynini.compose(input_fst, fst)
    
    # Extract string output
    res = output_fst.string()
    assert res == "पाँच"

def test_tamil_compilation():
    compiler = GrammarCompiler()
    fst = compiler.compile_language("ta")
    
    assert fst is not None
    input_fst = pynini.accep("5")
    output_fst = pynini.compose(input_fst, fst)
    assert output_fst.string() == "ஐந்து"

def test_bengali_compilation():
    compiler = GrammarCompiler()
    fst = compiler.compile_language("bn")
    
    assert fst is not None
    input_fst = pynini.accep("5")
    output_fst = pynini.compose(input_fst, fst)
    assert output_fst.string() == "পাঁচ"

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
