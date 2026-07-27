import re
import unicodedata
from typing import List, Dict, Any

class Token:
    def __init__(self, text: str, start: int, end: int, script_type: str):
        self.text = text
        self.start = start
        self.end = end
        self.script_type = script_type

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "script_type": self.script_type
        }

    def __repr__(self) -> str:
        return f"Token({self.text!r}, {self.start}, {self.end}, {self.script_type!r})"


class MultiScriptTokenizer:
    def __init__(self):
        # Define ordered regex patterns. Decimals, URLs, and hyphenated terms
        # are matched first to prevent script splitting and punctuation isolation.
        self.patterns = [
            ("URL", r'https?://[a-zA-Z0-9\-._~:/?#\[\]@!$&\'()*+,;=]+'),
            ("HYPHENATED", r'\w+(?:-\w+)+'),
            ("NUMERIC", r'[0-9\u0660-\u0669\u06F0-\u06F9\u0966-\u096F\u0BE6-\u0BEF\u09E6-\u09EF]+(?:[.,\u066B\u066C][0-9\u0660-\u0669\u06F0-\u06F9\u0966-\u096F\u0BE6-\u0BEF\u09E6-\u09EF]+)*'),
            ("PUNCTUATION", r"[.,\/#!$%\^&\*;:{}=\-_`~()?\u0964\u0965\u060C\u061B\u061F'\"«»]"),
            ("DEVANAGARI", r'[\u0900-\u097F\uA8E0-\uA8FF\U00011B00-\U00011B5F]+'),
            ("BENGALI", r'[\u0980-\u09FF]+'),
            ("TAMIL", r'[\u0B80-\u0BFF]+'),
            ("GURMUKHI", r'[\u0A00-\u0A7F]+'),
            ("GUJARATI", r'[\u0A80-\u0AFF]+'),
            ("ODIA", r'[\u0B00-\u0B7F]+'),
            ("TELUGU", r'[\u0C00-\u0C7F]+'),
            ("KANNADA", r'[\u0C80-\u0CFF]+'),
            ("MALAYALAM", r'[\u0D00-\u0D7F]+'),
            ("OL_CHIKI", r'[\u1C50-\u1C7F]+'),
            ("MEITEI_MAYEK", r'[\uABC0-\uABFF\uAAE0-\uAAF6]+'),
            ("ARABIC", r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]+'),
            ("LATIN", r'[a-zA-Z]+'),
        ]
        self.compiled_patterns = [(name, re.compile(pat)) for name, pat in self.patterns]

    def tokenize(self, input_str: str) -> List[Token]:
        # Normalize mixed NFC/NFD text to standard Unicode Canonical Composition form (NFC)
        normalized_str = unicodedata.normalize('NFC', input_str)
        tokens: List[Token] = []
        current_idx = 0
        text_len = len(normalized_str)

        while current_idx < text_len:
            # Check for whitespace first
            if normalized_str[current_idx].isspace():
                current_idx += 1
                continue

            matched = False
            for script_name, pattern in self.compiled_patterns:
                # Match pattern from the current position
                match = pattern.match(normalized_str, current_idx)
                if match:
                    matched_str = match.group(0)
                    start_pos = current_idx
                    end_pos = current_idx + len(matched_str)
                    tokens.append(Token(
                        text=matched_str,
                        start=start_pos,
                        end=end_pos,
                        script_type=script_name
                    ))
                    current_idx = end_pos
                    matched = True
                    break

            if not matched:
                # Fallback for unknown characters to prevent execution loops
                tokens.append(Token(
                    text=normalized_str[current_idx],
                    start=current_idx,
                    end=current_idx + 1,
                    script_type="UNKNOWN"
                ))
                current_idx += 1

        return tokens
