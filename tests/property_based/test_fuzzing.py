import pytest
from hypothesis import given, strategies as st
from src.tokenizer.core_tokenizer import MultiScriptTokenizer
from src.classifier.context_filters import ContextAnalysisTransducer
from src.classifier.ambiguity_resolver import SemanticContextClassifier

@given(st.text())
def test_tokenizer_robustness(input_text):
    # The tokenizer must never raise exceptions/crashes on arbitrary string input
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize(input_text)
    assert isinstance(tokens, list)
    
    # Reconstructing the non-whitespace text from tokens should be a subset of the original normalized string
    import unicodedata
    norm_input = unicodedata.normalize('NFC', input_text)
    reconstructed = "".join([t.text for t in tokens])
    # The length of reconstructed string must be <= normalized input
    assert len(reconstructed) <= len(norm_input)

@given(st.text())
def test_context_transducer_robustness(input_text):
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    
    tokens = tokenizer.tokenize(input_text)
    contextual_tokens = transducer.analyze_context(tokens)
    assert len(contextual_tokens) == len(tokens)
    for ct in contextual_tokens:
        assert isinstance(ct.features, dict)
        assert "has_left_currency_symbol" in ct.features

@given(st.text())
def test_classifier_robustness(input_text):
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    classifier = SemanticContextClassifier()
    
    tokens = tokenizer.tokenize(input_text)
    contextual_tokens = transducer.analyze_context(tokens)
    entities = classifier.classify_semantics(contextual_tokens)
    assert isinstance(entities, list)
