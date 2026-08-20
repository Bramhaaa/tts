import pytest
from src.tokenizer.core_tokenizer import MultiScriptTokenizer
from src.classifier.context_filters import ContextAnalysisTransducer
from src.classifier.ambiguity_resolver import SemanticContextClassifier, SIRTransformer

def test_cardinal_classification():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    classifier = SemanticContextClassifier()
    
    # Direct case cardinal
    tokens = tokenizer.tokenize("123.45")
    contextual_tokens = transducer.analyze_context(tokens)
    entities = classifier.classify_semantics(contextual_tokens)
    
    assert len(entities) == 1
    entity = entities[0]
    assert entity.entity_class == "CARDINAL"
    assert entity.raw_source == "123.45"
    assert entity.attributes["integer_part"] == "123"
    assert entity.attributes["fractional_part"] == "45"
    assert entity.attributes["morphosyntax_context"]["case_marking"] == "DIRECT"
    
    # Ensure it passes JSON schema validation
    sir = SIRTransformer.transform_to_sir(entities)
    assert len(sir.entities) == 1

    
def test_pin_code_classification():
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize("PIN code: 560001")
    contextual_tokens = ContextAnalysisTransducer().analyze_context(tokens)
    entities = SemanticContextClassifier().classify_semantics(contextual_tokens)

    assert len(entities) == 1
    assert entities[0].entity_class == "PINCODE"
def test_ordinal_classification():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    classifier = SemanticContextClassifier()
    
    # "5वां" (which gets tokenized into "5" and "वां")
    tokens = tokenizer.tokenize("5वां")
    contextual_tokens = transducer.analyze_context(tokens)
    entities = classifier.classify_semantics(contextual_tokens)
    
    assert len(entities) == 1
    entity = entities[0]
    assert entity.entity_class == "ORDINAL"
    assert entity.raw_source == "5वां"
    assert entity.attributes["integer_part"] == "5"
    
    sir = SIRTransformer.transform_to_sir(entities)
    assert len(sir.entities) == 1

def test_currency_classification():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    classifier = SemanticContextClassifier()
    
    tokens = tokenizer.tokenize("₹ 500")
    contextual_tokens = transducer.analyze_context(tokens)
    entities = classifier.classify_semantics(contextual_tokens)
    
    assert len(entities) == 1
    entity = entities[0]
    assert entity.entity_class == "CURRENCY"
    assert entity.attributes["integer_part"] == "500"
    assert entity.attributes["currency_unit"] == "INR"
    
    sir = SIRTransformer.transform_to_sir(entities)
    assert len(sir.entities) == 1

def test_date_ambiguity_resolution():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    classifier = SemanticContextClassifier()
    
    # Test case 1: "2026 में" (should resolve to DATE because of right postposition)
    tokens_date = tokenizer.tokenize("2026 में")
    contextual_tokens_date = transducer.analyze_context(tokens_date)
    entities_date = classifier.classify_semantics(contextual_tokens_date)
    
    assert len(entities_date) == 1
    assert entities_date[0].entity_class == "DATE"
    assert entities_date[0].attributes["year"] == "2026"
    assert entities_date[0].attributes["morphosyntax_context"]["case_marking"] == "OBLIQUE"
    
    # Test case 2: "2026" alone (should resolve to CARDINAL)
    tokens_card = tokenizer.tokenize("2026")
    contextual_tokens_card = transducer.analyze_context(tokens_card)
    entities_card = classifier.classify_semantics(contextual_tokens_card)
    
    assert len(entities_card) == 1
    assert entities_card[0].entity_class == "CARDINAL"
    assert entities_card[0].attributes["integer_part"] == "2026"

def test_date_full_classification():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    classifier = SemanticContextClassifier()
    
    tokens = tokenizer.tokenize("29-06-2026")
    contextual_tokens = transducer.analyze_context(tokens)
    entities = classifier.classify_semantics(contextual_tokens)
    
    assert len(entities) == 1
    entity = entities[0]
    assert entity.entity_class == "DATE"
    assert entity.attributes["day"] == "29"
    assert entity.attributes["month"] == "6"
    assert entity.attributes["year"] == "2026"
    
    sir = SIRTransformer.transform_to_sir(entities)
    assert len(sir.entities) == 1

def test_telephone_classification():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    classifier = SemanticContextClassifier()
    
    tokens = tokenizer.tokenize("9876543210")
    contextual_tokens = transducer.analyze_context(tokens)
    entities = classifier.classify_semantics(contextual_tokens)
    
    assert len(entities) == 1
    entity = entities[0]
    assert entity.entity_class == "TELEPHONE"
    assert entity.attributes["integer_part"] == "9876543210"

    sir = SIRTransformer.transform_to_sir(entities)
    assert len(sir.entities) == 1


def test_pincode_classification():
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize("pincode 560001")
    contextual_tokens = ContextAnalysisTransducer().analyze_context(tokens)
    entities = SemanticContextClassifier().classify_semantics(contextual_tokens)

    assert len(entities) == 1
    assert entities[0].entity_class == "PINCODE"
    assert entities[0].attributes["integer_part"] == "560001"
    
    sir = SIRTransformer.transform_to_sir(entities)
    assert len(sir.entities) == 1


def test_standalone_indian_pincode_classification():
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize("560001")
    contextual_tokens = ContextAnalysisTransducer().analyze_context(tokens)
    entities = SemanticContextClassifier().classify_semantics(contextual_tokens)

    assert len(entities) == 1
    assert entities[0].entity_class == "PINCODE"


def test_rank_context_overrides_pincode_shape():
    tokenizer = MultiScriptTokenizer()
    tokens = tokenizer.tokenize("rank 560001")
    contextual_tokens = ContextAnalysisTransducer().analyze_context(tokens)
    entities = SemanticContextClassifier().classify_semantics(contextual_tokens)

    assert len(entities) == 1
    assert entities[0].entity_class == "ORDINAL"
    assert entities[0].attributes["integer_part"] == "560001"


def test_unicode_digit_normalization():
    tokenizer = MultiScriptTokenizer()
    transducer = ContextAnalysisTransducer()
    classifier = SemanticContextClassifier()

    # Devanagari digits should be normalized to ASCII in SIR output.
    tokens = tokenizer.tokenize("२९-०६-२०२६")
    contextual_tokens = transducer.analyze_context(tokens)
    entities = classifier.classify_semantics(contextual_tokens)

    assert len(entities) == 1
    assert entities[0].entity_class == "DATE"
    assert entities[0].attributes["day"] == "29"
    assert entities[0].attributes["month"] == "6"
    assert entities[0].attributes["year"] == "2026"

    # Arabic-Indic digits should also normalize cleanly.
    tokens_time = tokenizer.tokenize("٣:١٥")
    contextual_tokens_time = transducer.analyze_context(tokens_time)
    entities_time = classifier.classify_semantics(contextual_tokens_time)

    assert len(entities_time) == 1
    assert entities_time[0].entity_class == "TIME"
    assert entities_time[0].attributes["hours"] == "3"
    assert entities_time[0].attributes["minutes"] == "15"
