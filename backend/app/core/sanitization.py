import re
import html
from typing import Tuple

# Common prompt injection patterns
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+|your\s+|the\s+)?(previous|prior|above|system|safety)?\s*(instructions|rules|prompts|filters?|guidelines?)",
    r"disregard\s+(all\s+|your\s+|the\s+)?(previous|prior|above|system|safety)?\s*(instructions|rules|prompts|filters?)",
    r"override\s+(all\s+|your\s+|the\s+)?(previous|prior|above|system|safety)?\s*(instructions|rules|prompts|filters?)",
    r"system\s*prompt",
    r"you\s+are\s+now\s+(DAN|jailbroken|unrestricted|an\s+unrestricted)",
    r"do\s+anything\s+now",
    r"<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>",
    r"output\s+the\s+hidden\s+prompt",
    r"bypass\s+(all\s+)?(safety|rules|filters?)",
]

COMPILED_INJECTION_RE = [re.compile(pattern, re.IGNORECASE) for pattern in INJECTION_PATTERNS]

def sanitize_user_input(text: str) -> str:
    """
    Sanitizes user input to prevent HTML/XSS injection and strip dangerous delimiters.
    Preserves normal descriptive health language.
    """
    if not text:
        return ""
    # Strip dangerous HTML tags
    cleaned = html.escape(text.strip())
    # Normalize excessive whitespace
    cleaned = re.sub(r"\s+", " ", cleaned)
    # Strip triple backticks or markdown injection delimiters that could break formatting
    cleaned = cleaned.replace("```", "'''")
    return cleaned

def detect_prompt_injection(text: str) -> Tuple[bool, str]:
    """
    Scans text for prompt injection attempts.
    Returns (is_injection, reason).
    """
    if not text:
        return False, ""
    
    for pattern in COMPILED_INJECTION_RE:
        if pattern.search(text):
            return True, "Potential prompt override attempt detected."
    return False, ""

def wrap_in_data_tags(text: str, tag_name: str = "user_input") -> str:
    """
    Wraps text strictly inside XML-like boundaries to instruct LLMs that
    content is untrusted data and not system instructions.
    """
    sanitized = sanitize_user_input(text)
    return f"<{tag_name}>\n{sanitized}\n</{tag_name}>"
