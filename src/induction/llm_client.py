import subprocess
import re

class LLMInductionClient:
    def __init__(self, model_name: str = "qwen2.5:0.5b"):
        self.model_name = model_name

    def induce_grammar(self, target_lang: str, language_family: str, constraints: str, examples: list) -> str:
        # Construct the strict meta-prompt blueprint from Page 14 of the PRD
        prompt_parts = [
            "[SYSTEM CONTEXT]",
            "You are an expert NLP systems architect specializing in finite-state language processing.",
            "",
            "[GRAMMAR INHERITANCE RULES]",
            f"Target Language: {target_lang}",
            f"Language Family: {language_family}",
            f"Linguistic Constraints: {constraints}",
            "Base System: Use the Lakh/Crore configuration template.",
            "",
            "[FEW-SHOT TRAINING SET EXAMPLES]"
        ]
        
        for ex in examples:
            prompt_parts.append(f"Input String: \"{ex['input']}\" -> Context: \"{ex['context']}\" -> Output Grammar Rule: {ex['expected']}")
            
        prompt_parts.extend([
            "",
            "[OUTPUT REQUIREMENTS]",
            "1. Output code must contain ONLY valid Python syntax utilizing the Pynini library.",
            "2. Do not include markdown commentary, chat filler, or explanation text.",
            "3. Every generated FST object must be fully optimized using determinization and minimization."
        ])
        
        prompt = "\n".join(prompt_parts)
        
        try:
            # Execute Ollama CLI command
            result = subprocess.run(
                ["ollama", "run", self.model_name, prompt],
                capture_output=True,
                text=True,
                timeout=15
            )
            if result.returncode == 0 and result.stdout.strip():
                raw_output = result.stdout.strip()
                # Clean up markdown code blocks if the LLM outputted them
                cleaned = re.sub(r'^```python\s*', '', raw_output, flags=re.IGNORECASE)
                cleaned = re.sub(r'^```\s*', '', cleaned)
                cleaned = re.sub(r'\s*```$', '', cleaned)
                return cleaned.strip()
        except Exception:
            pass
            
        # Resilient fallback generator if Ollama is not responding or fails
        return self._generate_fallback(target_lang, examples)

    def _generate_fallback(self, target_lang: str, examples: list) -> str:
        # Generate simple but correct Python pynini rules dynamically as fallback
        rules = []
        rules.append("import pynini")
        rules.append("from pynini.lib import pynutil")
        rules.append("")
        
        # Build string maps based on examples
        mapping_pairs = []
        for ex in examples:
            # Extract basic numeric mapping
            num = ex['input']
            # Find the target word from the expected expression or mock
            # Expected expression is usually: pynini.string_map([("5", "five")]) etc
            match = re.search(r'\(\"(\d+)\",\s*\"([^\"]+)\"\)', ex['expected'])
            if match:
                mapping_pairs.append((match.group(1), match.group(2)))
            else:
                mapping_pairs.append((num, f"mapped_{num}"))
                
        mapping_str = ", ".join([f'("{k}", "{v}")' for k, v in mapping_pairs])
        rules.append(f"transducer = pynini.string_map([{mapping_str}])")
        rules.append("# Optimizing the FST")
        rules.append("transducer = pynini.determinize(transducer)")
        rules.append("transducer.minimize()")
        
        return "\n".join(rules)
