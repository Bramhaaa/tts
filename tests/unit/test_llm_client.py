from src.induction.llm_client import LLMInductionClient


def test_llm_client_falls_back_when_ollama_is_unavailable(monkeypatch):
    def unavailable(*args, **kwargs):
        raise FileNotFoundError("ollama not found")

    monkeypatch.setattr("src.induction.llm_client.subprocess.run", unavailable)
    client = LLMInductionClient()

    code = client.induce_grammar(
        "hi",
        "indo_aryan",
        "cardinal numbers",
        [{"input": "5", "context": "", "expected": 'pynini.string_map([(\"5\", \"पाँच\")])'}],
    )

    assert client.last_source == "fallback"
    assert '("5", "पाँच")' in code
    assert "transducer" in code
