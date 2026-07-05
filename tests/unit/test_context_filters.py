import pytest
from src.tokenizer.core_tokenizer import MultiScriptTokenizer
from src.classifier.context_filters import ContextAnalysisTransducer

def test_context_currency_detection():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    
    tokens = tokenizer.tokenize("₹ 500")
    contextual_tokens = transducer.analyze_context(tokens)
    
    # "500" should be the second token
    number_token = contextual_tokens[1]
    assert number_token.token.text == "500"
    assert number_token.features["has_left_currency_symbol"] is True

def test_context_postposition_detection():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    
    # "5 में"
    tokens = tokenizer.tokenize("5 में")
    contextual_tokens = transducer.analyze_context(tokens)
    
    number_token = contextual_tokens[0]
    assert number_token.token.text == "5"
    assert number_token.features["has_right_postposition"] is True

def test_context_unit_detection():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    
    # "5 lakh"
    tokens = tokenizer.tokenize("5 lakh")
    contextual_tokens = transducer.analyze_context(tokens)
    
    number_token = contextual_tokens[0]
    assert number_token.token.text == "5"
    assert number_token.features["has_right_unit"] is True

def test_context_punctuation_surrounding():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    
    # "(2026)"
    tokens = tokenizer.tokenize("( 2026 )")
    contextual_tokens = transducer.analyze_context(tokens)
    
    # tokens are: '(', '2026', ')'
    number_token = contextual_tokens[1]
    assert number_token.token.text == "2026"
    assert number_token.features["is_surrounded_by_punctuation"] is True
