import pytest
import pynini
from src.tokenizer.core_tokenizer import MultiScriptTokenizer
from src.classifier.context_filters import ContextAnalysisTransducer
from src.classifier.ambiguity_resolver import SemanticContextClassifier, SIRTransformer
from src.compiler.graph_optimizer import GrammarCompiler

def test_end_to_end_hindi_normalization():
    # Input text containing a numeral
    text = "5"
    
    # 1. Ingest raw Unicode string and segment into tokens
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize(text)
    assert len(tokens) == 1
    assert tokens[0].text == "5"
    assert tokens[0].script_type == "NUMERIC"
    
    # 2. Extract syntactic context (sliding window)
    transducer = ContextAnalysisTransducer()
    contextual_tokens = transducer.analyze_context(tokens)
    assert len(contextual_tokens) == 1
    
    # 3. Map tokens to NSW taxonomic classes
    classifier = SemanticContextClassifier()
    entities = classifier.classify_semantics(contextual_tokens)
    assert len(entities) == 1
    assert entities[0].entity_class == "CARDINAL"
    assert entities[0].attributes["integer_part"] == "5"
    
    # 4. Convert into valid Semantic Intermediate Representation (SIR)
    sir = SIRTransformer.transform_to_sir(entities)
    assert len(sir.entities) == 1
    assert sir.entities[0]["entity_class"] == "CARDINAL"
    
    # 5. Compile and run the verbalization transducer
    compiler = GrammarCompiler()
    fst = compiler.compile_language("hi")
    
    # Compose input integer part with compiled FST verbalizer
    input_fst = pynini.accep(sir.entities[0]["attributes"]["integer_part"])
    output_fst = pynini.compose(input_fst, fst)
    
    # Output expanded words
    normalized_text = output_fst.string()
    assert normalized_text == "पाँच"

def test_end_to_end_tamil_normalization():
    text = "5"
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize(text)
    transducer = ContextAnalysisTransducer()
    contextual_tokens = transducer.analyze_context(tokens)
    classifier = SemanticContextClassifier()
    entities = classifier.classify_semantics(contextual_tokens)
    sir = SIRTransformer.transform_to_sir(entities)
    
    compiler = GrammarCompiler()
    fst = compiler.compile_language("ta")
    
    input_fst = pynini.accep(sir.entities[0]["attributes"]["integer_part"])
    output_fst = pynini.compose(input_fst, fst)
    assert output_fst.string() == "ஐந்து"

def test_end_to_end_bengali_normalization():
    text = "5"
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize(text)
    transducer = ContextAnalysisTransducer()
    contextual_tokens = transducer.analyze_context(tokens)
    classifier = SemanticContextClassifier()
    entities = classifier.classify_semantics(contextual_tokens)
    sir = SIRTransformer.transform_to_sir(entities)
    
    compiler = GrammarCompiler()
    fst = compiler.compile_language("bn")
    
    input_fst = pynini.accep(sir.entities[0]["attributes"]["integer_part"])
    output_fst = pynini.compose(input_fst, fst)
    assert output_fst.string() == "পাঁচ"
