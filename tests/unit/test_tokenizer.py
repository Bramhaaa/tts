import pytest
import unicodedata
from src.tokenizer.core_tokenizer import MultiScriptTokenizer, Token

def test_basic_tokenization():
    tokenizer = MultiScriptTokenizer()
    text = "Hello world! इस परियोजना"
    tokens = tokenizer.tokenize(text)
    
    assert len(tokens) == 5
    assert tokens[0].text == "Hello"
    assert tokens[0].script_type == "LATIN"
    assert tokens[1].text == "world"
    
    assert tokens[1].script_type == "LATIN"
    assert tokens[2].text == "!"
    assert tokens[2].script_type == "PUNCTUATION"
    assert tokens[3].text == "इस"
    assert tokens[3].script_type == "DEVANAGARI"
    assert tokens[4].text == "परियोजना"
    assert tokens[4].script_type == "DEVANAGARI"

def test_unicode_nfc_normalization():
    tokenizer = MultiScriptTokenizer()
    # NFD representation of Bengali 'কোটি' (vowel sign o U+09CB decomposes to e U+09C7 + aa U+09BE)
    nfd_text = unicodedata.normalize('NFD', "কোটি")
    assert nfd_text != "কোটি" # They are structurally different
    
    tokens = tokenizer.tokenize(nfd_text)
    # The output token must be normalized to NFC
    assert tokens[0].text == "কোটি"
    assert tokens[0].script_type == "BENGALI"

def test_decimal_and_grouped_numbers():
    tokenizer = MultiScriptTokenizer()
    text = "12.5 and 12,50,000"
    tokens = tokenizer.tokenize(text)
    
    # We expect: "12.5" (NUMERIC), "and" (LATIN), "12,50,000" (NUMERIC)
    assert len(tokens) == 3
    assert tokens[0].text == "12.5"
    assert tokens[0].script_type == "NUMERIC"
    assert tokens[1].text == "and"
    assert tokens[1].script_type == "LATIN"
    assert tokens[2].text == "12,50,000"
    assert tokens[2].script_type == "NUMERIC"

def test_urls():
    tokenizer = MultiScriptTokenizer()
    text = "Check http://example.com/api/v1?user=test for info."
    tokens = tokenizer.tokenize(text)
    
    assert tokens[1].text == "http://example.com/api/v1?user=test"
    assert tokens[1].script_type == "URL"
    assert tokens[len(tokens)-1].text == "."
    assert tokens[len(tokens)-1].script_type == "PUNCTUATION"

def test_hyphenated_terms():
    tokenizer = MultiScriptTokenizer()
    text = "Send e-mail regarding COVID-19."
    tokens = tokenizer.tokenize(text)
    
    assert tokens[1].text == "e-mail"
    assert tokens[1].script_type == "HYPHENATED"
    assert tokens[3].text == "COVID-19"
    assert tokens[3].script_type == "HYPHENATED"

def test_tamil_and_bengali_scripts():
    tokenizer = MultiScriptTokenizer()
    # Tamil: "ஒன்று", Bengali: "এক"
    text = "ஒன்று এক"
    tokens = tokenizer.tokenize(text)
    assert len(tokens) == 2
    assert tokens[0].text == "ஒன்று"
    assert tokens[0].script_type == "TAMIL"
    assert tokens[1].text == "এক"
    assert tokens[1].script_type == "BENGALI"


def test_arabic_script_and_digits():
    tokenizer = MultiScriptTokenizer()
    text = "اردو ١٢٣؟"
    tokens = tokenizer.tokenize(text)

    assert len(tokens) == 3
    assert tokens[0].text == "اردو"
    assert tokens[0].script_type == "ARABIC"
    assert tokens[1].text == "١٢٣"
    assert tokens[1].script_type == "NUMERIC"
    assert tokens[2].text == "؟"
    assert tokens[2].script_type == "PUNCTUATION"
