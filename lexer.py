"""
lexer.py — Lexical Analyzer for W++
Tokenizes source code into a structured token stream.

Supported token types:
  KEYWORD, IDENTIFIER, INTEGER_LITERAL, FLOAT_LITERAL,
  STRING_LITERAL, CHAR_LITERAL, OPERATOR, DELIMITER,
  SINGLE_LINE_COMMENT, MULTI_LINE_COMMENT, UNKNOWN
"""

import re
from collections import defaultdict

# ── Language definition ──────────────────────────────────────────────────────

KEYWORDS = {
    'int', 'float', 'char', 'void', 'string', 'double',
    'long', 'if', 'else', 'while', 'for', 'do', 'return'
}

# Order matters: longer/compound operators must come before shorter ones
OPERATORS = [
    '++', '--', '==', '!=', '<=', '>=', '+=', '-=', '*=', '/=',
    '+', '-', '*', '/', '=', '<', '>'
]

DELIMITERS = {';', ',', '(', ')', '{', '}', '[', ']'}

# ── Token patterns (order-sensitive) ────────────────────────────────────────

TOKEN_PATTERNS = [
    # Multi-line comment
    ('MULTI_LINE_COMMENT',  r'/\*.*?\*/'),
    # Single-line comment
    ('SINGLE_LINE_COMMENT', r'//[^\n]*'),
    # Float literal (must come before INTEGER)
    ('FLOAT_LITERAL',       r'\d+\.\d+'),
    # Integer literal
    ('INTEGER_LITERAL',     r'\d+'),
    # String literal
    ('STRING_LITERAL',      r'"(?:[^"\\]|\\.)*"'),
    # Character literal
    ('CHAR_LITERAL',        r"'(?:[^'\\]|\\.)'"),
    # Compound / single-char operators (longest match first handled by list order)
    ('OPERATOR',            r'\+\+|--|==|!=|<=|>=|\+=|-=|\*=|/=|[+\-*/=<>]'),
    # Delimiters
    ('DELIMITER',           r'[;,(){}\[\]]'),
    # Identifiers / keywords
    ('IDENTIFIER',          r'[A-Za-z_][A-Za-z0-9_]*'),
    # Whitespace (skip)
    ('WHITESPACE',          r'[ \t\r\n]+'),
    # Unknown character
    ('UNKNOWN',             r'.'),
]

MASTER_PATTERN = re.compile(
    '|'.join(f'(?P<{name}>{pat})' for name, pat in TOKEN_PATTERNS),
    re.DOTALL
)


# ── Main tokenizer ───────────────────────────────────────────────────────────

def tokenize(source_code: str) -> dict:
    """
    Tokenize the entire W++ source code.

    Parameters
    ----------
    source_code : str
        Raw source code string.

    Returns
    -------
    dict
        tokens         – list of token dicts
        summary        – counts per category
        line_dist      – tokens-per-line mapping
        keyword_stats  – per-keyword frequency
    """
    tokens = []
    line_number = 1

    for match in MASTER_PATTERN.finditer(source_code):
        kind  = match.lastgroup
        value = match.group()

        # Track line numbers (count newlines in the match)
        token_line = line_number
        line_number += value.count('\n')

        # Skip whitespace
        if kind == 'WHITESPACE':
            continue

        # Promote IDENTIFIER → KEYWORD when applicable
        if kind == 'IDENTIFIER' and value in KEYWORDS:
            kind = 'KEYWORD'

        tokens.append({
            'type':    kind,
            'lexeme':  value,
            'line':    token_line,
        })

    summary      = _build_summary(tokens)
    line_dist    = _build_line_distribution(tokens)
    keyword_stats = _build_keyword_stats(tokens)

    return {
        'tokens':        tokens,
        'summary':       summary,
        'line_dist':     line_dist,
        'keyword_stats': keyword_stats,
    }


# ── Helper statistics builders ───────────────────────────────────────────────

def _build_summary(tokens: list) -> dict:
    """
    Build summary counts grouped by broad category.

    Returns dict with keys:
      keywords, identifiers, literals, operators, delimiters, comments, total
    """
    counts = defaultdict(int)
    for tok in tokens:
        t = tok['type']
        if t == 'KEYWORD':
            counts['keywords'] += 1
        elif t == 'IDENTIFIER':
            counts['identifiers'] += 1
        elif t in ('INTEGER_LITERAL', 'FLOAT_LITERAL',
                   'STRING_LITERAL', 'CHAR_LITERAL'):
            counts['literals'] += 1
        elif t == 'OPERATOR':
            counts['operators'] += 1
        elif t == 'DELIMITER':
            counts['delimiters'] += 1
        elif t in ('SINGLE_LINE_COMMENT', 'MULTI_LINE_COMMENT'):
            counts['comments'] += 1
        else:
            counts['unknown'] += 1

    counts['total'] = len(tokens)
    return dict(counts)


def _build_line_distribution(tokens: list) -> dict:
    """
    Return a mapping { line_number: count } of tokens per source line.
    """
    dist = defaultdict(int)
    for tok in tokens:
        dist[str(tok['line'])] += 1
    return dict(dist)


def _build_keyword_stats(tokens: list) -> dict:
    """
    Return per-keyword frequency counts for the keyword statistics panel.
    """
    freq = defaultdict(int)
    for tok in tokens:
        if tok['type'] == 'KEYWORD':
            freq[tok['lexeme']] += 1
    return dict(freq)
