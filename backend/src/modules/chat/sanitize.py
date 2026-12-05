"""Remove links and images from model answers.

A poisoned document can get the model to emit a phishing link, or an image URL that
leaks the question when a client renders it. Genuine links are removed too.
"""
import re

REMOVED = "[link removed]"

_RULES = [
    (re.compile(r"!\[[^\]]*\](\([^)]*\)|\[[^\]]*\])"), ""),  # images
    (re.compile(r"(?m)^[ \t]*\[[^\]]+\]:[ \t]*\S+.*$"), ""),  # reference definitions
    (re.compile(r"\[([^\]]*)\](\([^)]*\)|\[[^\]]*\])"), r"\1"),  # links keep their text
    (re.compile(r"</?(a|img|iframe|script|link|video|audio|source|object|embed|svg|form)\b[^>]*>", re.I), ""),
    # bare and <autolinked> URLs; trailing sentence punctuation is kept
    (re.compile(r"<?(?:\b(?:https?|ftp|file)://|\bwww\.|\bmailto:|\bdata:(?=\w+/)|(?<![\w:/])//(?=[\w-]+\.))"
                r"[^\s<>()\"']*[^\s<>()\"'.,;:!?]>?", re.I), REMOVED),
]


def strip_links(text: str) -> str:
    for pattern, replacement in _RULES:
        text = pattern.sub(replacement, text)
    return text.strip()
