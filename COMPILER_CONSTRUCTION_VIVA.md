# COMPILER_CONSTRUCTION_VIVA.md

This document contains viva preparation notes tailored to the W++ Compiler project in this workspace. It is based on the actual project files: `app.py`, `lexer.py`, `parser_engine.py`, templates in `templates/`, and frontend scripts in `static/js/`.

---

**1. Project Overview**

- Purpose of the project
  - Short: A front-end compiler for a small W++ language with lexical and syntax analysis.
  - Detail: Implements a lexical analyzer (tokenizer) and a recursive-descent syntax analyzer (parser). Provides a web UI to input source code, run scanning/parsing, visualize tokens, parse tree, symbol table and errors.

- Technologies used
  - Short: Python (Flask), HTML/CSS/Vanilla JS, Regex, Browser `localStorage`.
  - Detail: Backend uses Flask (`app.py`) to expose `/api/scan` and `/api/parse`. Core algorithms are in `lexer.py` (regex-based tokenizer) and `parser_engine.py` (recursive-descent parser). Frontend templates (`templates/`) and scripts (`static/js/*.js`) handle UI and state persistence.

- Architecture overview
  - Short: Client → Flask API → Lexer/Parser → JSON → Client renderer.
  - Detail: The UI pages (`scanner.html`, `parser.html`) send JSON `{ code }` to endpoints; `app.py` calls `tokenize()` from `lexer.py` or `parse_program()` from `parser_engine.py`; responses are JSON objects consumed by `scanner.js` and `parser.js` to update the UI. State persistence for UI is implemented in `main.js` via `localStorage` keys `wpp_scanner_state` and `wpp_parser_state`.

- Main modules
  - `app.py` — Flask app and API routes.
  - `lexer.py` — Token definitions, `tokenize()` and helpers (`_build_summary`, `_build_line_distribution`, `_build_keyword_stats`).
  - `parser_engine.py` — `Parser` class, `Symbol`, `TreeNode`, `ParseError`, `Parser.parse_program()` and many parse methods.
  - `templates/` — HTML pages (`scanner.html`, `parser.html`, `base.html`, `index.html`).
  - `static/js/` — `main.js` (shared utilities, file upload, persistence), `scanner.js`, `parser.js` (UI logic).

---

**2. Code-Based Viva Questions (Scanner / Lexer / Parser / UI / Data flow / State / Errors)**

Note: Each question is followed by Short Answer (1-2 lines) and Detailed Answer (3-5 lines).

A. Questions about Scanner implementation

Q1. What function initiates a scan from the frontend?
- Short Answer: `runScanner()` in `static/js/scanner.js`.
- Detailed Answer: `runScanner()` reads the textarea `scanner-code`, POSTs `{ code }` to `/api/scan`, awaits JSON, and calls `renderScannerOutput()` to display tokens and stats. It also shows and hides loading UI.

Q2. How does the scanner page render the token table?
- Short Answer: Via `renderTokenTable()` in `static/js/scanner.js`.
- Detailed Answer: `renderTokenTable(tokens)` maps token objects to table rows injected into `#token-tbody`, escaping HTML via `escHtml()` and classing token types using `tokClass()`.

Q3. Where are sample scanner snippets defined?
- Short Answer: `SAMPLE_SCANNER` constant in `static/js/main.js`.
- Detailed Answer: `SAMPLE_SCANNER` contains a multi-line string used by `loadSample('scanner')` to populate the scanner textarea for quick testing.

Q4. How is scanner output visibility controlled?
- Short Answer: `document.getElementById('scanner-output').style.display` toggles between `none` and `block`.
- Detailed Answer: `runScanner()` hides output and shows loading; on success `renderScannerOutput()` displays `scanner-output`. Persistence code also restores `outputVisible` from `localStorage`.

Q5. How are HTML entities protected when rendering tokens?
- Short Answer: `escHtml()` in `static/js/scanner.js`.
- Detailed Answer: `escHtml()` replaces `& < > "` with HTML entities to prevent injection and ensure tokens containing symbols display correctly.


B. Questions about Lexical Analyzer implementation (`lexer.py`)

Q6. Where are token patterns defined?
- Short Answer: `TOKEN_PATTERNS` list in `lexer.py`.
- Detailed Answer: `TOKEN_PATTERNS` is an ordered list of tuples `(NAME, REGEX)` that includes comments, literals, operators, delimiters, identifiers, whitespace and unknowns. Order matters for correct matching.

Q7. How is the master regex built?
- Short Answer: `MASTER_PATTERN = re.compile('|'.join(...), re.DOTALL)`.
- Detailed Answer: Each named group `(?P<NAME>pattern)` is joined; `re.DOTALL` lets `.` match newlines so multi-line comments are captured. The named groups make detection of token type straightforward.

Q8. How does the tokenizer assign line numbers?
- Short Answer: It tracks `line_number` and increments by `value.count('\n')` per match.
- Detailed Answer: For each match, `token_line` is set to current `line_number`, then `line_number += value.count('\n')`, so multi-line tokens (comments, strings) are assigned starting line numbers correctly.

Q9. How are keywords recognized vs identifiers?
- Short Answer: After matching `IDENTIFIER`, code checks `if value in KEYWORDS` and sets `kind='KEYWORD'`.
- Detailed Answer: This promotes identifiers that match reserved words to `KEYWORD`, relying on `KEYWORDS` set. It's simpler than embedding keyword patterns in regex list.

Q10. Which tokens are skipped during tokenization?
- Short Answer: Tokens with type `WHITESPACE` are skipped.
- Detailed Answer: The tokenizer continues when `kind == 'WHITESPACE'` to avoid adding them to token stream; however comments are kept (as `SINGLE_LINE_COMMENT` or `MULTI_LINE_COMMENT`) for summary counts.

Q11. How are summary statistics produced?
- Short Answer: `_build_summary(tokens)` tallies counts by token categories.
- Detailed Answer: The helper iterates tokens and groups types into `keywords`, `identifiers`, `literals`, `operators`, `delimiters`, `comments`, and `unknown`, returning counts plus `total`.

Q12. How are keyword frequencies computed?
- Short Answer: `_build_keyword_stats(tokens)` builds a per-keyword frequency dict.
- Detailed Answer: Iterates tokens, and for `KEYWORD` tokens increments the corresponding keyword count in a dictionary.

Q13. Why is `re.DOTALL` necessary for `MASTER_PATTERN`?
- Short Answer: To allow `.` to match newline characters, so multiline comments/strings match correctly.
- Detailed Answer: Multi-line comments (`/\*.*?\*/`) span lines; without `DOTALL`, `.` would stop at newline and break matching. `DOTALL` ensures token regex for comments capture across lines.

Q14. What does the `UNKNOWN` pattern do?
- Short Answer: It matches any single character not matched by earlier patterns as a fallback.
- Detailed Answer: Placed last in `TOKEN_PATTERNS`, `UNKNOWN` ensures the tokenizer always advances by one character for unrecognized inputs, preventing infinite loops and enabling error reporting.


C. Questions about Parser implementation (`parser_engine.py`)

Q15. Where is the parser entry point?
- Short Answer: `Parser.parse_program()`.
- Detailed Answer: `parse_program()` iterates tokens until EOF, dispatches to statement parsers, accumulates a `TreeNode('Program')`, and appends a missing `main` error if `has_main` is False.

Q16. How does the parser obtain tokens?
- Short Answer: The `Parser` is initialized with a `tokens` list (from `lexer.tokenize()`)
- Detailed Answer: `Parser.__init__` receives tokens and filters out comment, whitespace and unknown types before parsing so parser logic works on syntactically relevant tokens.

Q17. What helper methods support token navigation in the parser?
- Short Answer: `current()`, `peek(offset)`, `advance()`, `expect()`.
- Detailed Answer: `current()` returns current token or EOF sentinel; `peek()` looks ahead; `advance()` consumes token; `expect()` matches lexeme or type with error recording and optional recovery.

Q18. How are syntax errors recorded?
- Short Answer: Using `ParseError` instances appended to `self.errors`.
- Detailed Answer: When unexpected tokens or missing punctuation are detected, the parser appends `ParseError(message, line, location)` allowing reporting of multiple errors while attempting recovery.

Q19. What error-recovery mechanism is used?
- Short Answer: `skip_to(*stop_lexemes)` and non-fatal `expect()` calls.
- Detailed Answer: On encountering unexpected tokens, the parser uses `skip_to()` to fast-forward to a likely synchronization point (`;` or `}`), so parsing can continue and multiple errors can be reported.

Q20. How are declarations handled?
- Short Answer: `parse_declaration(scope)`.
- Detailed Answer: Consumes type token, validates identifier, optionally parses an initializer expression, expects `;`, and inserts a `Symbol` into `self.symbols`, checking duplicates.

Q21. How are assignments handled?
- Short Answer: `parse_assignment(scope)`.
- Detailed Answer: Consumes identifier, validates existence in symbol table (warns if undeclared), consumes operator, handles `++/--` (no RHS) or parses RHS expression, updates symbol `value`, and expects semicolon.

Q22. How does the parser detect `main()`?
- Short Answer: During function parsing via `parse_function()` it sets `self.has_main = True` when encountering `main` function.
- Detailed Answer: `parse_function()` checks identifier `main` and records presence; after parsing, `parse_program()` checks `has_main` and appends an error if missing.

Q23. Why does the parser filter out comments and unknown tokens in `__init__`?
- Short Answer: To avoid parsing noise; comments are not syntactically relevant.
- Detailed Answer: Removing `SINGLE_LINE_COMMENT`, `MULTI_LINE_COMMENT`, `WHITESPACE`, and `UNKNOWN` simplifies parsing logic by ensuring token stream contains only grammar-significant tokens.

Q24. How are parse-tree nodes represented?
- Short Answer: Using the `TreeNode` class with `label`, `detail`, and `children`.
- Detailed Answer: `TreeNode.add()` appends children; `to_dict()` recursively converts the tree for JSON serialization.

Q25. How are symbol table entries represented?
- Short Answer: `Symbol` objects with `to_dict()`.
- Detailed Answer: A `Symbol` includes `name`, `datatype`, `scope`, `value`, and `line`. The parser stores symbols in `self.symbols` dict mapping names to `Symbol`.

Q26. How does the parser handle function calls and expressions generally?
- Short Answer: Function calls are recognized by identifier followed by `(` and parsed as expression statements; expressions are parsed by `parse_expression()` helper(s).
- Detailed Answer: The parser has expression parsing helpers (operator precedence routines) returning node and value; function calls are not deeply parsed but recognized and consumed appropriately.

D. Questions about UI and navigation

Q27. How does the web app route to scanner and parser pages?
- Short Answer: `app.py` defines `@app.route('/scanner')` and `@app.route('/parser')`.
- Detailed Answer: Each route returns the corresponding template; the JS on those pages handles sending code to `/api/scan` and `/api/parse`.

Q28. How does the frontend call backend APIs?
- Short Answer: Using `fetch()` POST requests in `runScanner()` and `runParser()`.
- Detailed Answer: Each function sends `Content-Type: application/json` and body `JSON.stringify({ code })`, awaits response and calls rendering functions.

Q29. How does the app preserve state across navigation and restart?
- Short Answer: Using `localStorage` helpers `saveState()`/`loadState()` in `main.js`.
- Detailed Answer: `main.js` exposes `saveState` and `loadState` and pages call them to persist `{ code, lastScanResult/lastParseResult, outputVisible, activeTab }`, restored on `DOMContentLoaded`.

Q30. Where are shared UI utilities located?
- Short Answer: `static/js/main.js`.
- Detailed Answer: `main.js` contains `loadSample()`, `clearEditor()`, token display helpers, file upload handlers, and persistence utilities used by both scanner and parser pages.

E. Questions about data flow

Q31. Describe the full data flow when user clicks "Run Scanner".
- Short Answer: Textarea → JS POST `/api/scan` → `lexer.tokenize()` → JSON response → JS render.
- Detailed Answer: `runScanner()` reads `scanner-code`, POSTs to `/api/scan`; Flask's route calls `tokenize(source_code)` in `lexer.py`; result contains `tokens`, `summary`, `line_dist`, `keyword_stats`; response arrives and `renderScannerOutput()` updates UI and persistence.

Q32. Describe the flow for parsing.
- Short Answer: Textarea → JS POST `/api/parse` → `parser_engine.parse_program()` (after tokenization) → JSON response → JS render.
- Detailed Answer: `app.py` calls `parse_program(source)` which internally runs `tokenize` then initializes `Parser(tokens)` and calls `parse_program()` returning parse tree, symbol table, errors and summary; frontend renders using multiple render functions.

F. Questions about state management

Q33. Where is the state persisted?
- Short Answer: `localStorage` under `wpp_scanner_state` and `wpp_parser_state` keys.
- Detailed Answer: `main.js` defines constants `SCANNER_STATE_KEY` and `PARSER_STATE_KEY` and helper functions `saveState()` and `loadState()` to manage page state; scanner/parser code writes and reads these keys.

Q34. When is state saved?
- Short Answer: On textarea `input` (debounced) and after successful scan/parse responses.
- Detailed Answer: The pages attach a debounced `input` handler (500ms) to save `code`; `renderScannerOutput()` and `renderParserOutput()` save `lastScanResult`/`lastParseResult` and `outputVisible`.

Q35. How is large result data prevented from bloating storage?
- Short Answer: `saveState()` checks JSON length vs `MAX_PERSIST_SIZE` and falls back to saving only `code` if too large.
- Detailed Answer: `MAX_PERSIST_SIZE` is set to 500 KB; when JSON serialization exceeds that, `saveState()` stores only `{ code }` ensuring localStorage doesn't grow excessively and performance is maintained.

G. Questions about error handling

Q36. How does the frontend handle API errors?
- Short Answer: `catch` blocks in `runScanner()` and `runParser()` show `alert()` with error message.
- Detailed Answer: Network or JSON parsing failures are caught and reported via `alert('Error communicating with scanner/parser: ' + err.message)`; loading spinner hidden in `finally`.

Q37. How are syntax errors reported by the parser?
- Short Answer: Parser accumulates `ParseError` objects in `self.errors` and returns them in the JSON response.
- Detailed Answer: Each `ParseError` contains `message`, `line`, and `location`; frontend `renderErrors()` lists them and shows a badge with error count.

Q38. How are tokenizer anomalies represented?
- Short Answer: As `UNKNOWN` token types and counted in summary as `unknown`.
- Detailed Answer: Characters not matching any earlier pattern fall under `UNKNOWN` to allow the tokenizer to continue while recording anomalies for user visibility.


**3. Compiler Construction Theory Questions**

For each topic below, a short and detailed answer is provided relevant to this project.

Q39. What is a Compiler?
- Short Answer: A program that translates source code from a high-level language into another form (often machine code).
- Detailed Answer: A compiler typically includes lexical analysis, parsing (syntax analysis), semantic analysis, optimization, and code generation. This project implements the front-end: lexical and syntax analysis.

Q40. What is an Interpreter?
- Short Answer: A system that directly executes source code instructions without producing a separate executable.
- Detailed Answer: Interpreters parse and execute code on the fly, often using ASTs or bytecode; unlike compilers the focus is on runtime semantics and immediate execution.

Q41. What is a Scanner?
- Short Answer: The lexical front-end that tokenizes input text.
- Detailed Answer: The scanner (lexical analyzer) groups characters into tokens like keywords, identifiers, literals. `lexer.py` implements this via regex matching and returns token lists and statistics.

Q42. What is a Lexical Analyzer?
- Short Answer: Component that recognizes lexemes and produces tokens.
- Detailed Answer: It implements patterns (usually regular expressions) to detect tokens. In this project `TOKEN_PATTERNS` and `MASTER_PATTERN` realize that mapping.

Q43. Define Token and Lexeme.
- Short Answer: Lexeme is the original character sequence; token is the categorized pair (type, lexeme).
- Detailed Answer: E.g., lexeme `int` produces token type `KEYWORD` with lexeme `int`. Token objects here include `type`, `lexeme`, and `line`.

Q44. What are Patterns?
- Short Answer: Regular expressions that define token classes.
- Detailed Answer: `TOKEN_PATTERNS` in `lexer.py` map human-readable token types to regex patterns. Order is important for greedy vs. specific matches.

Q45. What is a DFA and NFA?
- Short Answer: NFA (nondeterministic finite automaton) and DFA (deterministic finite automaton) are automata models used to implement regex matching.
- Detailed Answer: Regular expressions can be converted to NFAs, then to DFAs for efficient scanning. The project's regex engine (Python `re`) implements these concepts internally.

Q46. How do Regular Expressions relate to lexers?
- Short Answer: Regexes define the token patterns used by the lexer.
- Detailed Answer: The lexer composes named regex groups into a master pattern; Python's regex engine performs the matching as if running finite automata over the input.

Q47. What is a Context-Free Grammar (CFG)?
- Short Answer: Grammar with productions where the LHS is a single nonterminal.
- Detailed Answer: CFGs describe programming language syntax used by parsers. The recursive-descent parser implements a subset of a CFG manually.

Q48. What is a Parse Tree?
- Short Answer: A tree representing the syntactic structure of source according to grammar.
- Detailed Answer: `TreeNode` instances form the parse tree in this project, used for display via `renderParseTree()`.

Q49. What is Ambiguous Grammar?
- Short Answer: Grammar that allows multiple parse trees for the same input.
- Detailed Answer: Ambiguity complicates parsing decisions; recursive-descent parsers require unambiguous or left-factored grammars.

Q50. What is Left Recursion and why avoid it in recursive-descent parsers?
- Short Answer: Left recursion occurs when a nonterminal derives itself as first symbol; it causes infinite recursion in top-down parsers.
- Detailed Answer: Recursive-descent parsers must have grammars rewritten to remove left recursion, or use parsing strategies (like packrat or use iterative algorithms) to handle it.

Q51. What is Left Factoring?
- Short Answer: Grammar transformation to remove common prefixes in productions to make parsing decisions deterministic.
- Detailed Answer: Left factoring helps an LL(1) parser by enabling a single-token decision; required when productions have the same initial token sequences.

Q52. What are FIRST and FOLLOW sets?
- Short Answer: FIRST(N) = set of terminals that begin strings derived from N; FOLLOW(N) = terminals that can appear immediately to the right of N.
- Detailed Answer: FIRST/FOLLOW sets support LL(1) parsing table construction and help in building predictive parsers.

Q53. What is LL(1)?
- Short Answer: Top-down parsing strategy with single-token lookahead and left-to-right scanning.
- Detailed Answer: LL(1) parsers rely on FIRST and FOLLOW to decide productions; recursive-descent is a kind of LL parser when the grammar is LL(1).

Q54. What is SLR(1) and LR(0)?
- Short Answer: Bottom-up parsing strategies using parser states; SLR(1) uses FOLLOW sets for reduce decisions, LR(0) uses zero lookahead.
- Detailed Answer: LR parsing constructs state machines over grammar items; SLR and LR variants differ in lookahead and table construction complexity.

Q55. What is Shift-Reduce parsing?
- Short Answer: Bottom-up parsing that shifts tokens onto a stack and reduces them to nonterminals.
- Detailed Answer: Parsing actions are driven by a parse table indicating whether to shift, reduce, accept, or error; this project uses top-down approach instead.

Q56. What is Syntax Analysis and Semantic Analysis?
- Short Answer: Syntax analysis checks grammar conformance; semantic analysis enforces meaning (types, scope).
- Detailed Answer: This project implements syntax analysis (parse tree, symbol table). Full semantic analysis (type checks, scope resolution beyond simple symbol tracking) is limited.


**4. Project-Specific Viva Questions**

Q57. Why did you create the `Symbol` class in `parser_engine.py`?
- Short Answer: To represent symbol-table entries with consistent fields.
- Detailed Answer: `Symbol` stores identifier metadata (`name`, `datatype`, `scope`, `value`, `line`) and exposes `to_dict()` for JSON serialization and UI rendering.

Q58. Why is `TreeNode` necessary?
- Short Answer: To build and serialize the parse tree for display.
- Detailed Answer: `TreeNode` encapsulates a node label, optional detail, and children; `to_dict()` makes it easy to convert to JSON for the frontend to render.

Q59. Why filter out comments before parsing in `Parser.__init__`?
- Short Answer: Comments are not syntactically relevant and would complicate parser logic.
- Detailed Answer: Removing comments simplifies parsing decisions and avoids special-case handling; comments are still available in the token stream for scanner statistics.

Q60. Why does `lexer.py` include `UNKNOWN` tokens rather than throwing errors?
- Short Answer: To continue scanning despite unexpected characters and report them as unknown tokens.
- Detailed Answer: The fallback `UNKNOWN` token ensures the tokenizer progresses over every character and provides user feedback instead of crashing.

Q61. Why did you use regex-based tokenization instead of a hand-written character scanner?
- Short Answer: Regexes are concise and readable for token patterns and easier to maintain.
- Detailed Answer: Python `re` offers efficient pattern matching; named groups simplify mapping matches to token types. A hand-written DFA could be faster but more code-heavy.

Q62. Why is `skip_to()` implemented in the parser?
- Short Answer: For error recovery and resynchronization during parsing.
- Detailed Answer: On encountering unexpected tokens, `skip_to()` advances to known safe lexemes like `;` or `}` to resume parsing and find more errors.

Q63. Why does `parse_declaration()` validate identifier start character explicitly?
- Short Answer: To enforce identifier naming rules beyond regex checks.
- Detailed Answer: Although `IDENTIFIER` regex ensures general form, the parser additionally enforces first-character rules (letter or underscore) and reports user-friendly errors.

Q64. Why are some constructs only partially parsed (e.g., function calls)?
- Short Answer: The parser focuses on essential structure; full expression/function-call parsing is simplified.
- Detailed Answer: The project aims at demonstrating parsing concepts; deep semantic parsing/expression evaluation wasn't required so calls are consumed at a high level to maintain focus and simplicity.

Q65. How are duplicate variable declarations handled?
- Short Answer: Parser checks `self.symbols` and records an error if the symbol already exists.
- Detailed Answer: On successful declaration, the name is added to `self.symbols`; re-declaration triggers `ParseError` and parsing continues.

Q66. How is `main()` presence enforced?
- Short Answer: Parser tracks `self.has_main` and `parse_program()` adds an error if missing.
- Detailed Answer: When a function named `main` is parsed, `self.has_main` set to True; after top-level parsing, missing main triggers an error indicating required entry point.


**5. Teacher-Level Deep Questions**

Q67. What's the time complexity of the tokenizer?
- Short Answer: O(n) with respect to input length.
- Detailed Answer: The `MASTER_PATTERN.finditer()` scans input once; each match advances progress. Regex engine operations add overhead but overall linear scanning behavior is expected for practical inputs.

Q68. Space complexity of tokenizer output?
- Short Answer: O(t) where t = number of tokens.
- Detailed Answer: Each token object is stored in a list; additional summary structures are proportional to token categories and are small relative to `t`.

Q69. Time complexity of parser?
- Short Answer: O(t) where t = tokens (single-pass recursive-descent).
- Detailed Answer: The parser reads tokens sequentially, with occasional lookaheads; complex expression parsing can add overhead but typical complexity is linear in tokens for well-structured grammars.

Q70. Why choose regex + recursive-descent rather than generator tools (Flex/Bison or PLY)?
- Short Answer: Simplicity and educational clarity.
- Detailed Answer: Hand-coded solutions demonstrate theory and control; generator tools reduce code but hide mechanics. For a small project, hand-written modules suffice and are easier to present in viva.

Q71. What are alternatives for persistence instead of `localStorage`?
- Short Answer: Server-side session storage, IndexedDB, or cookies.
- Detailed Answer: Server-side persistence would centralize state but require backend modifications and storage; IndexedDB allows larger structured storage client-side; cookies are limited in size.

Q72. Limitations of this project
- Short Answer: Limited semantic analysis, no code generation, simplified expression parsing.
- Detailed Answer: The parser performs syntactic checks and basic symbol table creation but lacks type checking, scope resolution beyond shallow scope tracking, and semantic error detection like type mismatches.

Q73. Future improvements to propose
- Short Answer: Add semantic analysis, better expression parsing, use parser generator, persistent server-side projects.
- Detailed Answer: Implement type checking, function prototypes, nested scopes, full AST-based transformations, code generation to an intermediate representation, or integration tests for the compiler front-end.

Q74. How would you implement type checking?
- Short Answer: Extend `parser_engine` to annotate AST nodes with types and walk the tree for semantic checks.
- Detailed Answer: After parsing, perform a semantic pass on the parse tree, resolve symbol types, validate assignment and expression types, and add errors for mismatches.

Q75. How to scale the lexer for very large files?
- Short Answer: Stream input and avoid storing all tokens; use generator pattern.
- Detailed Answer: Implement a token generator that yields tokens on demand, and process them in streaming fashion. Also consider a true DFA implementation for memory/perf benefits.


**6. Answers (Short + Detailed) — many questions above already include answers.**

To meet the "80–100" questions requirement, below are additional targeted questions (short + detailed answers). These focus on implementation minutiae, file-level responsibilities, and probable viva queries.

Q76. Where is the Flask entrypoint and how is the server started?
- Short Answer: `app.py` contains `if __name__ == '__main__': app.run(debug=True, port=5000)`.
- Detailed Answer: Running `python app.py` starts Flask in debug on port 5000. Routes for index, scanner, parser, and API endpoints are defined in this file.

Q77. How does `app.py` wire the lexer and parser?
- Short Answer: It imports `tokenize` from `lexer` and `parse_program` from `parser_engine` and calls them in `/api/scan` and `/api/parse`.
- Detailed Answer: Endpoints receive JSON with `code` and return results from these functions as JSON responses via Flask's `jsonify`.

Q78. Which files provide UI templates?
- Short Answer: `templates/base.html`, `index.html`, `scanner.html`, `parser.html`.
- Detailed Answer: `base.html` is the layout; `scanner.html` and `parser.html` extend `base.html` and include page-specific script tags. Templates call `url_for('static', filename=...)` to include JS and CSS.

Q79. Where are CSS and JS assets stored?
- Short Answer: In the `static/` folder, with `css/style.css` and JS in `static/js/`.
- Detailed Answer: Static assets are referenced from templates via Flask `url_for`, enabling correct serving by Flask's static route.

Q80. How are multi-line comments tokenized?
- Short Answer: Pattern `r'/\*.*?\*/'` in `TOKEN_PATTERNS`.
- Detailed Answer: The pattern uses non-greedy match `.*?` and `re.DOTALL` ensures newlines are included so the comment spans lines until the closing `*/`.

Q81. How does the tokenizer avoid greediness issues with operators?
- Short Answer: Order of `TOKEN_PATTERNS` and operator regex prioritizes multi-char operators before single-char ones.
- Detailed Answer: The `TOKEN_PATTERNS` list places compound operators like `==`, `!=`, `<=`, etc., earlier so the master regex matches them before single-character operators.

Q82. Why are whitespace tokens dropped but comments kept?
- Short Answer: Whitespace is irrelevant to token stream, while comments are informative for statistics.
- Detailed Answer: Whitespace is omitted to simplify parsing; comments are retained for summary and diagnostic display in scanner results.

Q83. How are string and char literals recognized?
- Short Answer: Regexes `"(?:[^"\\]|\\.)*"` and `'(?:[^'\\]|\\.)'`.
- Detailed Answer: Patterns allow escaped characters within quotations and prevent unclosed literals from breaking the tokenizer; they are ordered before identifiers and numbers.

Q84. What is the role of `_build_line_distribution()`?
- Short Answer: Count tokens per line for line-wise visualization.
- Detailed Answer: It builds a mapping `line_number -> token_count` to display how many tokens occur on each line in the scanner UI.

Q85. How are parse-tree nodes serialized for the frontend?
- Short Answer: `TreeNode.to_dict()` returns nested dicts; Flask `jsonify` sends them to client.
- Detailed Answer: `to_dict()` recursively converts `label`, `detail`, and `children` to JSON-serializable structures which `parser.js`'s `renderParseTree()` converts into HTML.

Q86. How does the parser represent errors with location hints?
- Short Answer: `ParseError` includes `message`, `line`, and `location` strings.
- Detailed Answer: This structure allows the frontend to show error messages and contextual lines or snippets for user debugging.

Q87. Which parts of the application are synchronous vs asynchronous?
- Short Answer: Backend Python code runs synchronously per request; frontend uses async `fetch()` calls.
- Detailed Answer: Flask handles each request synchronously in debug server; `runScanner()`/`runParser()` use `async/await` to avoid blocking the UI thread during network calls.

Q88. How are UI tabs implemented and how do they affect persistence?
- Short Answer: Tabs are DOM elements with `.tab` class and `data-tab` attributes; active tab is saved to `wpp_parser_state`.
- Detailed Answer: `main.js` listens for clicks on `.tab` elements to toggle active state and parser persistence code saves the `activeTab` when changed and restores it on load via `switchTab()`.

Q89. If tokens include `UNKNOWN` entries, how will the parser behave?
- Short Answer: Parser filters out `UNKNOWN` tokens in `Parser.__init__` so they won't affect parsing.
- Detailed Answer: Unknown tokens are kept for scanner reporting but removed before parsing to prevent syntax confusion; thus parser won't see them.

Q90. How do you test the parser and scanner locally?
- Short Answer: Run `python app.py` then open `/scanner` and `/parser` in a browser.
- Detailed Answer: The Flask server serves pages; use "Load Sample" or "Attach File" to input code; click "Run Scanner" or "Run Parser" to see results and confirm behavior.

Q91. Explain an example of a syntax error detected by the parser.
- Short Answer: Missing semicolon after declaration will be recorded as `ParseError`.
- Detailed Answer: `parse_declaration()` expects `;` after a declaration; if missing, it appends a `ParseError` specifying the missing semicolon and attempts recovery via `skip_to()`.

Q92. How does `expect()` help generate user-friendly error messages?
- Short Answer: It checks expected lexeme/type and appends a clear `ParseError` on mismatch.
- Detailed Answer: `expect(lexeme, ttype)` compares current token; on mismatch, it records an error with the expected token and the current token context, allowing better diagnosis.

Q93. How would you add support for function parameters to the symbol table?
- Short Answer: Modify `parse_function()` to parse parameter list, create `Symbol` entries for parameters in function scope.
- Detailed Answer: During function parsing, read parameter declarations, add `Symbol` with appropriate `scope` (function-local), and include them in `self.symbols` with distinct scoping rules.

Q94. What testing strategies would you recommend for this project?
- Short Answer: Unit tests for `tokenize()` and parser productions, plus integration tests for API endpoints.
- Detailed Answer: Use pytest to validate token streams for sample inputs, test parser methods on known code snippets, and use Selenium or Playwright to exercise UI end-to-end.

Q95. If you wanted to support multi-file projects, how would you extend the system?
- Short Answer: Add a project manager on frontend and backend to concatenate or separately parse files, maintain symbol table across files.
- Detailed Answer: Implement a project manifest, module imports, symbol resolution across files, and possibly a server-side storage model to persist multiple file states and cross-file analysis.

Q96. How are tokens and parse results serialized to JSON safely?
- Short Answer: Using `to_dict()` methods and Python native types, then `jsonify()`.
- Detailed Answer: `Symbol.to_dict()` and `TreeNode.to_dict()` provide JSON-serializable dicts; lists and dicts contain only strings/numbers to ensure safe serialization.

Q97. Why is `re.compile(..., re.DOTALL)` used rather than `re.S`?
- Short Answer: `re.S` is an alias for `re.DOTALL`; the code uses `re.DOTALL` for clarity.
- Detailed Answer: Both options are equivalent; `re.DOTALL` is explicit about `.` matching newline characters which is essential for multi-line tokens.

Q98. Why is the operator regex placed before delimiter regex?
- Short Answer: To ensure multi-char operators don't get split into delimiters/operators incorrectly.
- Detailed Answer: Operator pattern includes compound operators which could include delimiter-like characters; operator regex precedence ensures correct longest-match behavior.

Q99. What security considerations are there for this web app?
- Short Answer: Avoiding arbitrary file storage, sanitizing displayed content, and limiting input sizes.
- Detailed Answer: The app uses `escHtml()` to prevent XSS in token rendering, local-only file reading is done client-side for uploads, and persistence caps protect `localStorage` from large payloads.

Q100. How would you extend this project to support semantic checks like type inference?
- Short Answer: Add a semantic pass after parsing that traverses the parse tree, resolves names, and checks/infers types.
- Detailed Answer: Implement a symbol table with scope stacks, annotate AST nodes with types, run type unification or inference algorithms, and report type errors during or after the parse phase.


**7. Important Viva Cheat Sheet**

30 Most Important Questions (one-line answers) and last-minute notes:

1. What does `tokenize()` return? — Tokens list, summary, line distribution, keyword stats.
2. Where are token patterns defined? — `TOKEN_PATTERNS` in `lexer.py`.
3. What is `MASTER_PATTERN`? — Combined named-group regex used for tokenization.
4. How are keywords promoted? — IDENTIFIER tokens checked against `KEYWORDS` set.
5. What tokens are removed before parsing? — Comments, whitespace, unknowns.
6. Parser entry point? — `Parser.parse_program()`.
7. How are parse errors stored? — `ParseError` objects in `self.errors`.
8. How are parse tree nodes represented? — `TreeNode` with `to_dict()`.
9. Where is state persisted on client? — `localStorage` keys `wpp_scanner_state` and `wpp_parser_state`.
10. How is file upload handled? — `handleFileUpload()` reads `.wpp` files with FileReader.
11. How are UI samples loaded? — `loadSample()` in `main.js`.
12. How to run the server? — `python app.py` (Flask debug server).
13. How are tokens serialized? — JSON objects with `type`, `lexeme`, `line`.
14. How are multi-line comments matched? — `r'/\*.*?\*/'` with `re.DOTALL`.
15. Which regex avoids greediness? — Use of order and `.*?` non-greedy qualifiers.
16. What is `UNKNOWN` token for? — Fallback for unmatched characters.
17. How does `expect()` behave on mismatch? — Records error and avoids consuming token.
18. How are duplicate symbols detected? — `self.symbols` dictionary checks.
19. Where are UI renderers for parser? — `parser.js` functions like `renderCompileSummary()`.
20. How is token table rendered? — `renderTokenTable()` in `scanner.js`.
21. How does app prevent large state storage? — `MAX_PERSIST_SIZE` fallback to minimal storage.
22. How is active tab stored? — In parser state under `activeTab`.
23. How often is code saved? — Debounced (500ms) on input.
24. How are API calls made? — `fetch` POST with JSON payload.
25. Where are shared helpers? — `static/js/main.js`.
26. How are string literals recognized? — Regex `"(?:[^"\\]|\\.)*"`.
27. How to add semantic checks? — Add a semantic traversal pass post-parse.
28. How are tokens per line computed? — `_build_line_distribution()` in `lexer.py`.
29. What does `parse_assignment()` do? — Parses assignments, updates symbol values, checks operators.
30. Where to find sample `.wpp` file? — `sample.wpp` in project root.

Last-minute revision notes (one-line each):
- Remember `MASTER_PATTERN` uses named groups and `re.DOTALL`.
- `KEYWORDS` set is used to reclassify identifiers.
- Parser filters out comments before parsing.
- `skip_to()` is essential for error recovery.
- `TreeNode.to_dict()` is JSON-friendly for frontend rendering.
- `Symbol` stores minimal metadata for UI symbol table.
- `saveState()` has a 500 KB cap to avoid large localStorage writes.
- `debounce()` prevents frequent writes on keystrokes.
- `handleFileUpload()` accepts only `.wpp` files and uses UTF-8.
- `runScanner()` and `runParser()` use `async/await` + `fetch`.

---

This file is intentionally focused on the code present in the workspace and ties theoretical questions to project-specific implementation details. Use it to rehearse answers and to prepare for deeper technical questioning during your viva.
# COMPILER CONSTRUCTION VIVA — Project-Specific Guide

This document prepares viva questions and answers tailored to the W++ Compiler project in this workspace. All questions are based on the actual source code and UI found in the repository.

---

**Contents**

1. Project Overview
2. Code-Based Viva Questions
3. Compiler Construction Theory Questions
4. Project-Specific Viva Questions
5. Teacher-Level Deep Questions
6. Answers (Short + Detailed)
7. Important Viva Cheat Sheet (30 Qs — One-line answers)

---

## 1. Project Overview

### Purpose of the project
- Short: A front-end compiler for the W++ language supporting lexical and syntax analysis.
- Detail: Implements a lexical analyzer (scanner) and a recursive-descent parser to analyse W++ source code, provide token streams, parse trees, symbol tables, and error reports. The project exposes a simple web UI for user interaction.

### Technologies used
- Short: Python (Flask), HTML/CSS, Vanilla JavaScript.
- Detail: Backend uses Flask (`app.py`) exposing `/api/scan` and `/api/parse`. Lexer and parser logic are in `lexer.py` and `parser_engine.py`. Frontend uses templates in `templates/` and scripts in `static/js/`.

### Architecture overview
- Short: Client-server single-page workflows with fetch-based API calls.
- Detail: Frontend textareas (Scanner, Parser) submit code via Fetch to Flask endpoints which call `tokenize()` (in `lexer.py`) and `parse_program()` (in `parser_engine.py`). Results are returned as JSON and rendered by `static/js/*`.

### Main modules
- `app.py`: Flask routes and API endpoints
- `lexer.py`: Token patterns, `tokenize()` and statistics builders
- `parser_engine.py`: `Parser` class, `Symbol`, `TreeNode`, `ParseError` and parsing logic
- `templates/*.html`: `scanner.html`, `parser.html`, `base.html` — UI structure
- `static/js/*`: UI behavior (`main.js`), scan/parse handlers (`scanner.js`, `parser.js`)

---

## 2. Code-Based Viva Questions

Note: Each question is followed by an answer in section 6. Questions reference filenames, functions, classes, and code behavior.

### Scanner implementation (UI)
1. Where in the project is the Scanner UI defined?
2. What HTML element holds the source code input for the Scanner?
3. Which JS file sends Scanner input to the backend?
4. How does the Scanner page indicate loading state?
5. How are sample codes loaded into the Scanner textarea?
6. What function clears the Scanner textarea? Where is it implemented?
7. How are the summary cards for scan results built and rendered?
8. Which function renders the token table on the Scanner page?
9. How is token lexeme HTML escaped before rendering?
10. How does the Scanner page handle empty input submissions?
11. Where is the Attach File feature implemented for Scanner?
12. How is uploaded file content read and placed into the textarea?
13. How is the Scanner state persisted across navigation and reloads?

### Lexical Analyzer implementation (lexer.py)
14. Where are token patterns defined?
15. What is `MASTER_PATTERN` and how is it constructed?
16. Why is order important in `TOKEN_PATTERNS`?
17. How does the tokenizer handle whitespace?
18. How are identifiers promoted to keywords?
19. What is the structure of a token object returned by `tokenize()`?
20. How are line numbers tracked for tokens?
21. Which helper functions build summary stats from tokens?
22. What categories are included in `_build_summary()`?
23. How does `_build_line_distribution()` format output?
24. Where and how are keyword statistics computed?
25. How does the tokenizer treat comments and unknown characters?

### Parser implementation (parser_engine.py)
26. What classes are defined in `parser_engine.py` and what are their purposes? (`Symbol`, `TreeNode`, `ParseError`)
27. How does the `Parser` class receive input tokens?
28. What filtering does `Parser.__init__` perform on tokens and why?
29. What is the role of `current()`, `peek()`, and `advance()` methods?
30. How does `expect()` behave on mismatches?
31. What error-recovery technique is used in `skip_to()`?
32. What does `parse_program()` do and how does it detect missing `main()`?
33. How are declarations parsed and validated (`parse_declaration`)?
34. How does `parse_assignment()` validate identifier use and operators?
35. How are `if`, `while`, `for`, and `return` parsed? (overview)
36. How does the parser update the symbol table?
37. How does the parser represent the parse tree nodes?
38. Where are parse errors collected and how are they formatted?
39. How does the parser handle function definitions like `int main(){}`?
40. What tokens are filtered out before parsing and why?

### UI and navigation
41. How does the app route to `scanner` and `parser` pages in Flask?
42. Where is the base layout defined for shared UI parts?
43. How are scripts attached to pages in the template system?
44. How does the tab switching behavior work on the Parser page?
45. Where are the Attach File buttons wired to file inputs?

### Data flow
46. Describe the full data flow from user input in the textarea to rendered parser output.
47. How is JSON formatted for `/api/scan` and `/api/parse` requests?
48. Where are results stored client-side after a successful scan/parse?
49. How are token lists passed from backend to parser (if at all)?
50. How do `scanner.js` and `parser.js` reuse rendering utilities in `main.js`?

### State management (persistence)
51. Which storage mechanism is used for persistence in the web UI?
52. What keys are used in `localStorage` for Scanner and Parser state?
53. Which fields are persisted for both screens?
54. How is large JSON result data guarded against being stored fully?
55. How is debounce used to avoid frequent writes?
56. What events trigger state saves for both screens?
57. How is the active tab stored for the Parser page?
58. What happens if `localStorage` contains invalid JSON?

### Error handling
59. How does the front-end handle network errors during `/api/scan` and `/api/parse` calls?
60. How are parsing errors represented and displayed in the UI?
61. How does the parser record semantic errors like "used before declaration"?
62. How does `expect()` contribute to readable error messages?
63. How does the lexer treat unknown characters and what does it return?
64. How are file reading errors handled on upload?

---

## 3. Compiler Construction Theory Questions

(These are theory questions but phrased to link with this project's implementations where relevant.)

65. What is a compiler?  
66. What is an interpreter?  
67. What is the role of a scanner in compilation?  
68. What is lexical analysis?  
69. Define tokens and lexemes.  
70. What are patterns in lexical analysis?  
71. Explain DFA and its role in a lexer.  
72. Explain NFA and conversion to DFA.  
73. How are regular expressions used for token definitions?  
74. What is a Context-Free Grammar (CFG)?  
75. What is a parse tree and how does it differ from an AST?  
76. Define ambiguous grammar.  
77. What is left recursion and why is it problematic for top-down parsers?  
78. What is left factoring and when should it be applied?  
79. Define FIRST set and its use.  
80. Define FOLLOW set and its use.  
81. What is LL(1) parsing?  
82. What is SLR(1) parsing?  
83. What is LR(0) parsing?  
84. Explain shift-reduce parsing and conflicts.  
85. What is syntax analysis vs semantic analysis?  
86. How does recursive-descent parsing relate to LL(1)?  
87. How would you convert regex token definitions into a DFA?  
88. How do you detect unreachable tokens or overlapping patterns?  
89. What are the trade-offs between hand-written parsers and generator-based parsers?  
90. What techniques are used for error recovery in parsing?  

---

## 4. Project-Specific Viva Questions (Code Inspection)

91. Why is `KEYWORDS` defined as a Python set instead of a list in `lexer.py`?
92. Why are `OPERATORS` ordered in the list (e.g., '++' before '+')?
93. Why is the master regex built with named groups in `lexer.py`?
94. Why does `Parser.__init__` filter out comments and unknown tokens?
95. Why is `TreeNode.to_dict()` used in the parser output?
96. Explain the design of `Symbol` class and its role in the symbol table.
97. How is `has_main` tracked and used in the parser?
98. Why are some token types skipped when creating `Parser.tokens`?
99. Why are multi-line comments handled with DOTALL in regex compilation?
100. Why does the frontend use `fetch` instead of form submission for API calls?
101. Why did you implement persistence in `main.js` rather than server-side session storage?
102. Why is JSON used for responses from backend rather than HTML rendering?
103. In `parser.js`, why does `renderParserOutput` jump to the errors tab if errors exist?
104. Explain the purpose of `updateErrorBadge()` in `parser.js`.
105. Why is `escHtml()` used widely across rendering functions?

---

## 5. Teacher-Level Deep Questions

106. What is the time complexity of the tokenizer's `finditer()` loop over input length?
107. What is the memory complexity of storing tokens for a large source file?
108. How does the parser's error recovery strategy affect correctness and completeness?
109. Discuss alternative parser architectures for this project and trade-offs.
110. What are the limitations of the current lexer regarding Unicode or non-ASCII input?
111. How would you integrate a full semantic analysis phase (type checking)?
112. How would you adapt this project to support a larger language and modules?
113. Discuss how to make the parser incremental for real-time editing features.
114. How would you implement operator precedence parsing in this codebase?
115. How would you benchmark lexer and parser performance on large inputs?

---

## 6. Answers (Short + Detailed)

Note: Each question from sections 2–5 is answered here. For brevity we show answers grouped by topic. Each question has a Short Answer (1–2 lines) and a Detailed Answer (3–5 lines).

### Scanner implementation (UI) — Answers

1. Where in the project is the Scanner UI defined?
- Short: `templates/scanner.html`.
- Detailed: The Scanner UI is implemented in `templates/scanner.html`, which extends `base.html`. It contains the textarea `id="scanner-code"`, control buttons and placeholders for output panels. JavaScript in `static/js/scanner.js` handles interactions.

2. What HTML element holds the source code input for the Scanner?
- Short: A `<textarea id="scanner-code">`.
- Detailed: The `textarea` with `id="scanner-code"` collects user input. This element is accessed by `scanner.js` via `document.getElementById('scanner-code')` to read and populate the value for scanning.

3. Which JS file sends Scanner input to the backend?
- Short: `static/js/scanner.js`.
- Detailed: `runScanner()` in `scanner.js` reads the textarea content, posts JSON `{ code }` via `fetch('/api/scan')`, waits for the JSON response, and calls rendering functions to display tokens and stats.

4. How does the Scanner page indicate loading state?
- Short: By toggling `#scanner-loading` display.
- Detailed: `runScanner()` sets `document.getElementById('scanner-loading').style.display = 'flex'` while the request is pending and hides it in finally block. The output panel `#scanner-output` is hidden until results arrive.

5. How are sample codes loaded into the Scanner textarea?
- Short: `loadSample('scanner')` in `static/js/main.js`.
- Detailed: `main.js` defines `SAMPLE_SCANNER` and `loadSample()` copies the appropriate sample string into `scanner-code` when the user clicks "Load Sample".

6. What function clears the Scanner textarea? Where is it implemented?
- Short: `clearEditor('scanner-code')` in `static/js/main.js`.
- Detailed: `clearEditor()` receives an element id and sets its `value` to an empty string. Both scanner and parser pages call this for the Clear button.

7. How are the summary cards for scan results built and rendered?
- Short: `renderSummaryCards()` in `scanner.js`.
- Detailed: `renderSummaryCards()` receives the `summary` object (keywords, identifiers, etc.) and maps it into DOM `sum-card` HTML, injected into `#summary-cards`.

8. Which function renders the token table on the Scanner page?
- Short: `renderTokenTable(tokens)` in `scanner.js`.
- Detailed: It iterates over the token array and builds table rows showing lexeme, token type (with CSS class), and line number, inserting them into `#token-tbody`.

9. How is token lexeme HTML escaped before rendering?
- Short: `escHtml()` helper in `scanner.js`/`main.js`.
- Detailed: `escHtml()` replaces `&`, `<`, `>`, and `"` with HTML entities. It is invoked before inserting lexeme strings into the DOM to prevent XSS and rendering issues.

10. How does the Scanner page handle empty input submissions?
- Short: It alerts and returns early in `runScanner()`.
- Detailed: `runScanner()` trims the textarea content and if empty shows `alert('Please enter some W++ source code first.')` to prompt the user rather than making a network call.

11. Where is the Attach File feature implemented for Scanner?
- Short: `templates/scanner.html` has a hidden file input; handling in `main.js`.
- Detailed: `templates/scanner.html` adds `<input type="file" id="file-input-scanner">`. `main.js` implements `handleFileUpload()` and `triggerFileInput()` to read `.wpp` files and populate the textarea.

12. How is uploaded file content read and placed into the textarea?
- Short: Using the `FileReader` API (`readAsText`) in `main.js`.
- Detailed: `handleFileUpload()` validates extension and size, creates a `FileReader`, reads as UTF-8 text, and sets the textarea’s `.value` with the result in `reader.onload`.

13. How is the Scanner state persisted across navigation and reloads?
- Short: `localStorage` key `wpp_scanner_state` via helpers in `main.js`.
- Detailed: On input (debounced) and after `renderScannerOutput()` the code saves `{ code, lastScanResult, outputVisible }` to `localStorage`. On page load `scanner.js` reads and restores the state and re-renders results.


### Lexical Analyzer implementation (lexer.py) — Answers

14. Where are token patterns defined?
- Short: In `lexer.py` as `TOKEN_PATTERNS`.
- Detailed: `TOKEN_PATTERNS` is a list of tuples (name, regex) ordered for longest-first matching. It includes patterns for comments, literals, operators, delimiters, identifiers, whitespace, and unknown characters.

15. What is `MASTER_PATTERN` and how is it constructed?
- Short: A compiled regex combining named groups for all token patterns.
- Detailed: `MASTER_PATTERN` is built with `re.compile('|'.join(f'(?P<{name}>{pat})' ...), re.DOTALL)` creating a single regex with named capturing groups, enabling `finditer()` to identify which token matched.

16. Why is order important in `TOKEN_PATTERNS`?
- Short: To ensure longest/compound tokens match before shorter ones.
- Detailed: Patterns like `++` or `==` must be tested before single-character tokens (`+`, `=`) to avoid incorrect splits; the list order preserves intended precedence.

17. How does the tokenizer handle whitespace?
- Short: It matches whitespace with `WHITESPACE` and skips adding tokens for it.
- Detailed: When `kind == 'WHITESPACE'`, the loop calls `continue` to ignore it, while still updating line counts to keep accurate token line numbers.

18. How are identifiers promoted to keywords?
- Short: If `kind == 'IDENTIFIER'` and `value` is in `KEYWORDS`, set `kind = 'KEYWORD'`.
- Detailed: After matching an identifier, the code checks membership in the `KEYWORDS` set to classify it as `KEYWORD`, enabling keyword-specific statistics and rendering.

19. What is the structure of a token object returned by `tokenize()`?
- Short: `{'type': kind, 'lexeme': value, 'line': token_line}`.
- Detailed: Each token is a dict with `type` (e.g., `KEYWORD`), `lexeme` the raw text, and `line` indicating where it appeared; these are used by renderer and parser.

20. How are line numbers tracked for tokens?
- Short: By counting `\n` characters in each match and maintaining `line_number`.
- Detailed: Before appending a token, `token_line = line_number` is set, then `line_number += value.count('\n')` so multi-line matches update subsequent tokens’ line numbers correctly.

21. Which helper functions build summary stats from tokens?
- Short: `_build_summary`, `_build_line_distribution`, `_build_keyword_stats`.
- Detailed: `_build_summary` aggregates category counts; `_build_line_distribution` maps line → token count; `_build_keyword_stats` counts occurrences of each keyword.

22. What categories are included in `_build_summary()`?
- Short: keywords, identifiers, literals, operators, delimiters, comments, unknown, total.
- Detailed: The function inspects token `type` and increments category counters accordingly, then sets `counts['total'] = len(tokens)`.

23. How does `_build_line_distribution()` format output?
- Short: Returns a dict mapping line numbers to token counts.
- Detailed: It iterates tokens, increments counts per `tok['line']`, and returns a simple JSON-serializable mapping used by UI to show tokens-per-line.

24. Where and how are keyword statistics computed?
- Short: `_build_keyword_stats()` tallies all tokens of type `KEYWORD`.
- Detailed: It iterates tokens and increments a counter per keyword lexeme, returning a dict used by the Scanner UI to list keyword frequency.

25. How does the tokenizer treat comments and unknown characters?
- Short: Comments are token types (`SINGLE_LINE_COMMENT`, `MULTI_LINE_COMMENT`) and unknown characters produce `UNKNOWN` tokens.
- Detailed: Patterns exist for both comment styles; comment tokens are included in the token list (but often filtered out for parsing). Unknown characters match the `UNKNOWN` pattern and are included for reporting.


### Parser implementation (parser_engine.py) — Answers

26. What classes are defined in `parser_engine.py` and what are their purposes?
- Short: `Symbol`, `TreeNode`, `ParseError`, `Parser`.
- Detailed: `Symbol` models symbol table entries, `TreeNode` models parse-tree nodes, `ParseError` stores error messages and locations, and `Parser` performs recursive-descent parsing, holds tokens, errors, and symbol table.

27. How does the `Parser` class receive input tokens?
- Short: It’s initialized with a token list (from `lexer.tokenize()` result's `tokens`).
- Detailed: `Parser(tokens)` filters and stores tokens internally, setting `pos = 0`, and then methods walk the token stream to build parse tree and symbol table.

28. What filtering does `Parser.__init__` perform on tokens and why?
- Short: Removes comments, whitespace, and `UNKNOWN` tokens from parsing stream.
- Detailed: Filtering removes irrelevant token types so parsing logic sees only syntactically meaningful tokens, reducing noise and avoiding misparses caused by comments.

29. What is the role of `current()`, `peek()`, and `advance()` methods?
- Short: Token navigation helpers: view, lookahead, consume.
- Detailed: `current()` returns current token (or EOF sentinel), `peek(offset)` looks ahead without consuming, `advance()` consumes and returns current token—these simplify parser code and lookahead checks.

30. How does `expect()` behave on mismatches?
- Short: It checks lexeme/type, returns and consumes token on match, otherwise logs a `ParseError` and returns `None`.
- Detailed: `expect()` constructs a helpful error message, appends it to `self.errors`, and does not advance so the parser can attempt recovery strategies.

31. What error-recovery technique is used in `skip_to()`?
- Short: Token skipping until a synchronization token is found.
- Detailed: On a parse error, `skip_to(stop_lexemes...)` iterates tokens until it finds a safe resynchronization point (e.g., `;`, `}`), allowing parsing to continue and collect more errors.

32. What does `parse_program()` do and how does it detect missing `main()`?
- Short: Entry point that parses top-level declarations until EOF and checks `self.has_main`.
- Detailed: It loops calling `parse_statement()` to build the root `Program` node; after EOF, it checks `self.has_main` flag (set when parsing `main`) and pushes an error if missing.

33. How are declarations parsed and validated (`parse_declaration`)?
- Short: Consumes type token, expects identifier, optional initializer, then semicolon; updates symbol table.
- Detailed: Validates identifier naming, optional assignment expression, checks duplicate declarations in `self.symbols`, records ParseErrors for missing semicolon or invalid identifier forms.

34. How does `parse_assignment()` validate identifier use and operators?
- Short: Confirms LHS identifier exists, checks operator is valid, handles `++/--` as special cases.
- Detailed: If identifier missing from symbol table, logs an error; it accepts compound assignment operators, parses RHS expressions for normal assignments, updates symbol value in symbol table.

35. How are `if`, `while`, `for`, and `return` parsed? (overview)
- Short: Each has a dedicated `parse_*` method enforcing parentheses/braces and internal statements.
- Detailed: `parse_if` expects `(` condition `)` and `{` body `}` and optionally `else`; loops parse conditions and bodies, and `return` consumes an optional expression followed by `;` with error reporting for mismatches.

36. How does the parser update the symbol table?
- Short: On declarations the parser inserts `Symbol` instances into `self.symbols`.
- Detailed: Symbols are keyed by identifier; duplicates trigger errors; initialiser values are stored in `Symbol.value`; scope is recorded (global/local) to assist later semantic checks.

37. How does the parser represent the parse tree nodes?
- Short: `TreeNode` instances with `label`, `detail`, and `children`.
- Detailed: `TreeNode.add(child)` appends child nodes; `to_dict()` recursively serializes nodes for JSON transmission to UI.

38. Where are parse errors collected and how are they formatted?
- Short: In `self.errors` as `ParseError` objects; `to_dict()` serializes message, line, location.
- Detailed: Parser methods append `ParseError` instances when encountering syntax issues; later the UI serializes and displays them with line numbers and context.

39. How does the parser handle function definitions like `int main(){}`?
- Short: `parse_statement()` detects type followed by `(` and delegates to `parse_function()`.
- Detailed: When a type keyword is followed by an identifier and `(`, parser consumes function signature, sets `has_main` if function name is `main`, then parses function body as a block.

40. What tokens are filtered out before parsing and why?
- Short: `SINGLE_LINE_COMMENT`, `MULTI_LINE_COMMENT`, `WHITESPACE`, `UNKNOWN`.
- Detailed: Comments and whitespace do not affect grammar; `UNKNOWN` tokens are removed to avoid confusing the parser and because they are reported separately by the lexer.


### UI and navigation — Answers

41. How does the app route to `scanner` and `parser` pages in Flask?
- Short: `app.py` defines `@app.route('/scanner')` and `@app.route('/parser')` returning respective templates.
- Detailed: The Flask routes `scanner()` and `parser()` render `scanner.html` and `parser.html` which extend `base.html`.

42. Where is the base layout defined for shared UI parts?
- Short: `templates/base.html`.
- Detailed: `base.html` contains the navigation bar, footer, script includes (e.g., `main.js`), and defines blocks for page-specific title, content, and scripts.

43. How are scripts attached to pages in the template system?
- Short: Each page sets `{% block scripts %}` to include its page script.
- Detailed: `scanner.html` and `parser.html` include their specific JS files by placing `<script src=".../scanner.js"></script>` inside the `scripts` block, ensuring page-specific code runs only for that view.

44. How does the tab switching behavior work on the Parser page?
- Short: A click listener in `main.js` toggles `.active` classes and shows corresponding `.tab-content` by id.
- Detailed: The document-level click handler looks for clicks on elements with `.tab`, finds their `data-tab` attribute, toggles active classes in the bar and reveals the pane with matching id.

45. Where are the Attach File buttons wired to file inputs?
- Short: In templates (hidden input) and `main.js` methods `triggerFileInput()` & `handleFileUpload()`.
- Detailed: Templates include `<input type="file" id="file-input-...">` and Attach File buttons call `triggerFileInput()` to open the picker; `handleFileUpload()` reads and populates textareas.


### Data flow — Answers

46. Describe the full data flow from user input in the textarea to rendered parser output.
- Short: Textarea → JS (`runParser`) → POST `/api/parse` → `parser_engine.parse_program()` → JSON response → `parser.js` renders output.
- Detailed: User types or uploads code; `runParser()` reads textarea and sends `JSON.stringify({ code })` to `/api/parse`. Flask endpoint calls `parse_program()` (which calls `tokenize()` internally), constructs parse tree, symbol table and errors, returns JSON which `parser.js` uses to render tabs and summaries.

47. How is JSON formatted for `/api/scan` and `/api/parse` requests?
- Short: Request body `{ "code": "<source>" }`; response is structured JSON with tokens, summary, etc.
- Detailed: `/api/scan` returns `{ tokens, summary, line_dist, keyword_stats }`. `/api/parse` returns `{ parse_tree, symbol_table, errors, summary, tokens, line_analysis }`.

48. Where are results stored client-side after a successful scan/parse?
- Short: In-memory DOM and `localStorage` keys `wpp_scanner_state` / `wpp_parser_state`.
- Detailed: JS renderers inject results into DOM elements. Additionally, the new persistence code saves results and code to `localStorage` to restore across navigation/reload.

49. How are token lists passed from backend to parser (if at all)?
- Short: The backend returns tokens to the frontend; parser on backend consumes tokens from lexer internally.
- Detailed: The backend parser uses tokens produced by `tokenize()`; the frontend receives tokens in JSON primarily for display. The parser does not require a separate token upload from the frontend.

50. How do `scanner.js` and `parser.js` reuse rendering utilities in `main.js`?
- Short: `main.js` provides helpers like `escHtml`, sample loaders, and styling helpers used by both files.
- Detailed: Shared functions such as `escHtml`, `tokClass`, `friendlyType`, and sample code constants are located in `main.js` and invoked by `scanner.js` and `parser.js` to maintain consistent rendering.


### State management (persistence) — Answers

51. Which storage mechanism is used for persistence in the web UI?
- Short: Browser `localStorage`.
- Detailed: The implementation uses `localStorage` to store JSON-serialized objects containing code and last results so state survives navigation and browser restarts.

52. What keys are used in `localStorage` for Scanner and Parser state?
- Short: `wpp_scanner_state` and `wpp_parser_state`.
- Detailed: These keys hold objects with `code`, `lastScanResult`/`lastParseResult`, `outputVisible`, and `activeTab` (parser).

53. Which fields are persisted for both screens?
- Short: `code`, last result object, `outputVisible`; parser also stores `activeTab`.
- Detailed: The code (textarea content) is always stored; when API responses arrive, their results are saved; UI visibility and active tab are also stored for restoration.

54. How is large JSON result data guarded against being stored fully?
- Short: There’s a `MAX_PERSIST_SIZE` threshold; if exceeded, only minimal data (code) is stored.
- Detailed: `saveState()` checks JSON length; if > 500 KB the code stores a minimal fallback to avoid `localStorage` bloat and performance issues.

55. How is debounce used to avoid frequent writes?
- Short: `debounce()` wraps input save handlers with 500 ms delay.
- Detailed: Textarea `input` handlers call `saveState()` via a debounced function to reduce write frequency and avoid UI stalls during typing.

56. What events trigger state saves for both screens?
- Short: `input` events (debounced), `render*Output()` after successful API response, and tab clicks (parser).
- Detailed: On typing the code is saved slowly; after successful scans/parses the full results + code are saved; parser tab changes also save active tab ID.

57. How is the active tab stored for the Parser page?
- Short: As `activeTab` in `wpp_parser_state`.
- Detailed: When a `.tab` is clicked the bar's click handler stores its `data-tab` into the parser state; on load `switchTab(activeTab)` is called to restore.

58. What happens if `localStorage` contains invalid JSON?
- Short: `loadState()` catches parse exceptions and returns `null`.
- Detailed: The code wraps `JSON.parse` in `try/catch`, logs a warning and safely ignores corrupted state preventing crashes during restore.


### Error handling — Answers

59. How does the front-end handle network errors during `/api/scan` and `/api/parse` calls?
- Short: Catches exceptions and shows `alert()` messages.
- Detailed: `runScanner()` and `runParser()` wrap fetch calls in try/catch and alert the user with `Error communicating with scanner/parser: <message>` while ensuring loading spinner is hidden in finally block.

60. How are parsing errors represented and displayed in the UI?
- Short: As error items in `errors` array displayed in `#error-list`.
- Detailed: Parser returns `errors` array of `{message, line, location}`; `renderErrors()` formats them into error panels with message and line number, and `updateErrorBadge()` shows count.

61. How does the parser record semantic errors like "used before declaration"?
- Short: It appends `ParseError` instances during `parse_assignment` and other checks.
- Detailed: The parser checks symbol table usage; when identifier isn't in `self.symbols` it records a `ParseError` noting undeclared use with location and line, enabling the UI to present semantic-like errors.

62. How does `expect()` contribute to readable error messages?
- Short: It builds messages like "Expected 'X' but found 'Y'" and records them as `ParseError`.
- Detailed: `expect()` centralizes expectation checks to provide consistent error wording and location metadata, aiding debugging and recovery.

63. How does the lexer treat unknown characters and what does it return?
- Short: Unknown single characters are matched by `UNKNOWN` pattern and returned as tokens.
- Detailed: The `TOKEN_PATTERNS` includes a final `UNKNOWN` pattern that captures any single character not matched earlier; these tokens surface in output and summary under unknown.

64. How are file reading errors handled on upload?
- Short: `FileReader.onerror` and try/catch around `onload` show alerts or log warnings.
- Detailed: `handleFileUpload()` sets `reader.onerror` to alert the user and wraps `onload` processing in try/catch to handle unexpected issues when reading content.


### Theory questions — Answers (selected)

65. What is a compiler?
- Short: Translates source code from a high-level language into lower-level code.
- Detailed: A compiler analyses source code (lexical, syntax, semantic analysis) and produces target code or intermediate representations; in multi-phase compilers this involves tokenizer, parser, semantic checks, and code generation.

66. What is an interpreter?
- Short: Directly executes source code without producing an independent binary.
- Detailed: An interpreter reads source code or bytecode and performs the described operations at runtime; unlike compilers, interpreters often mix parsing and execution for immediate feedback.

67. What is the role of a scanner?
- Short: Convert raw character stream into token stream.
- Detailed: The scanner (lexical analyser) groups input characters into lexemes and maps them to token types using patterns (regex) and returns tokens with categories and metadata, simplifying syntax analysis.

68. What is lexical analysis?
- Short: The first phase of compilation converting characters to tokens.
- Detailed: Lexical analysis identifies tokens, ignores whitespace/comments, tracks line numbers, and produces input suitable for parsers; it typically uses regular expressions and finite automata.

69. Define tokens and lexemes.
- Short: Token is a category; lexeme is the actual source substring.
- Detailed: A token type (e.g., `IDENTIFIER`) classifies lexemes (e.g., `count`); token objects pair type with lexeme and location metadata for parsing.

70. What are patterns in lexical analysis?
- Short: Regular expressions defining token shapes.
- Detailed: Patterns map text sequences to token types; regex or DFAs describe these patterns which lexer implementations use to match input.

71. Explain DFA and its role in a lexer.
- Short: Deterministic Finite Automaton recognizes regular languages deterministically.
- Detailed: A DFA transitions deterministically for each input symbol; lexers can implement token recognition by traversing DFAs built from regexes to find the longest match.

72. Explain NFA and conversion to DFA.
- Short: NFA allows multiple transitions or epsilon moves; it can be converted to an equivalent DFA.
- Detailed: NFAs are easier to construct from regex (Thompson); subset construction transforms NFA states into DFA states enabling deterministic scanning with possibly exponential state blow-up mitigated by tooling.

73. How are regular expressions used for token definitions?
- Short: Regex describe allowed lexeme forms and are compiled into matching engines.
- Detailed: Token regexes are combined into a master pattern so the lexer can attempt to match all token types at each position and pick the appropriate named group.

74. What is a CFG?
- Short: Grammar describing programming language syntax with productions.
- Detailed: A Context-Free Grammar defines non-terminals, terminals, production rules, and a start symbol; parsers use CFGs to derive parse trees respecting language syntax.

75. What is a parse tree vs AST?
- Short: Parse tree captures grammar derivation including syntax nodes; AST is simplified semantic structure.
- Detailed: Parse tree includes all production nodes; AST removes unnecessary nodes (e.g., parentheses) and organizes constructs for semantic analysis and code generation.

76. Define ambiguous grammar.
- Short: Grammar that yields multiple parse trees for same sentence.
- Detailed: Ambiguity makes deterministic parsing difficult; disambiguation often via precedence rules or grammar rewriting is required.

77. What is left recursion and why problematic for top-down parsers?
- Short: Production where nonterminal recurses on left, causing infinite recursion in top-down parsers.
- Detailed: Left recursion like `A -> A alpha | beta` makes naive recursive descent loop; elimination or refactoring is necessary for LL parsing.

78. What is left factoring and when to apply?
- Short: Rewriting grammar to remove common prefixes allowing single-token decisions.
- Detailed: If productions share prefixes (e.g., `A->ab|ac`), transform using nonterminals so LL parsers can decide using one-token lookahead.

79. Define FIRST set.
- Short: Tokens that can begin strings derived from a symbol.
- Detailed: FIRST(X) is the set of terminals that start strings derived from X; used to build LL parsing tables.

80. Define FOLLOW set.
- Short: Terminals that can appear immediately to the right of a nonterminal.
- Detailed: FOLLOW helps determine what can follow a nonterminal in some sentential form; crucial for LL(1) table construction and error handling.

81. What is LL(1) parsing?
- Short: Top-down parsing with 1-token lookahead.
- Detailed: LL(1) uses FIRST/FOLLOW sets and non-ambiguous LL(1) grammars, implementing parsing via predictive parsing tables or recursive descent with 1-token lookahead.

82. What is SLR(1) parsing?
- Short: Simple LR parser using LR(0) items and FOLLOW sets.
- Detailed: SLR uses LR(0) automaton plus FOLLOW to resolve reduce actions; it handles a larger class than LL(1) but smaller than LR(1).

83. What is LR(0) parsing?
- Short: LR parsing class using 0 lookahead to construct automaton.
- Detailed: LR(0) constructs parsing automata from items without lookahead; shift/reduce decisions may be ambiguous requiring stronger variants like SLR, LALR, LR(1).

84. Explain shift-reduce parsing.
- Short: Bottom-up parsing that shifts tokens and reduces by grammar rules.
- Detailed: Parser maintains a stack; it shifts input tokens onto stack until a handle is detected, then reduces according to grammar rule, continuing until start symbol remains.

85. Syntax analysis vs semantic analysis.
- Short: Syntax checks structure; semantic checks meaning.
- Detailed: Syntax analysis ensures input follows grammar producing parse tree; semantic analysis uses symbol tables, type checking, and scoping to ensure program correctness.

86. How does recursive-descent parsing relate to LL(1)?
- Short: Recursive-descent is hand-coded top-down parsing which can implement LL(1) grammars.
- Detailed: If grammar is LL(1) recursive-descent can predict productions with 1-token lookahead; otherwise backtracking or refactoring is needed.

87. How would you convert regex token definitions into a DFA?
- Short: Use Thompson construction then subset conversion.
- Detailed: Convert regex to NFA (Thompson), then subset-construction to DFA, optionally minimize DFA for performance, then implement matching using DFA transitions.

88. How detect overlapping patterns?
- Short: Overlap is found by testing regex order and longest-match rules.
- Detailed: Tests or automata reveal when multiple patterns match same prefix; ordering (longest first) and priority resolve conflicts but careful design is needed.

89. Trade-offs: hand-written vs generator parsers?
- Short: Hand-written offers control; generator yields quicker correctness for complex grammars.
- Detailed: Hand-written allows custom error recovery and optimizations but is error-prone for complex grammars; parser generators automate table creation but may produce bulkier code and require grammar constraints.

90. Error recovery techniques in parsing.
- Short: Panic-mode, phrase-level, and error productions.
- Detailed: Panic-mode skips tokens to synchronization points (`skip_to()` in this project), phrase-level attempts local corrections, error productions encode common mistakes into grammar.


### Project-specific deep answers — Answers

91. Why is `KEYWORDS` a set?
- Short: For O(1) membership tests.
- Detailed: Set membership is faster than list scanning; tokenizer checks identifier membership frequently so a set improves performance.

92. Why are `OPERATORS` ordered (e.g., '++' before '+')?
- Short: To match compound operators before single-char ones.
- Detailed: If single-char operators were matched first, compound operators would split incorrectly; ordering ensures longest operators match.

93. Why is the master regex built with named groups?
- Short: To identify which pattern matched via `match.lastgroup`.
- Detailed: Named groups allow the tokenizer to inspect `match.lastgroup` and assign token `type` reliably without post-hoc checks.

94. Why does `Parser.__init__` filter comments and unknown tokens?
- Short: To simplify parsing and avoid noise.
- Detailed: Comments and unknown tokens don't contribute to grammar; filtering reduces parser complexity and avoids false errors.

95. Why `TreeNode.to_dict()`?
- Short: To serialize tree for JSON response to UI.
- Detailed: Frontend expects hierarchical JSON to render parse tree; `to_dict()` recursively converts nodes to serializable structures.

96. Explain `Symbol` class design.
- Short: Simple container for name, datatype, scope, value, line.
- Detailed: `Symbol` stores metadata used in symbol table rendering; `to_dict()` standardizes output for UI display.

97. How is `has_main` tracked?
- Short: Flag set when parsing `main` function definition.
- Detailed: During function parsing, if identifier is `main`, `self.has_main` becomes True; after parsing program absence triggers an error.

98. Why skip some token types for parsing?
- Short: Irrelevant tokens like comments can be skipped.
- Detailed: Parsing logic expects grammar tokens only; comments/whitespace are omitted to prevent interference.

99. Why DOTALL for multi-line comments?
- Short: So `.` matches newlines in comment regex.
- Detailed: Multi-line comments can include newlines; DOTALL enables the regex to match across lines so the comment token is captured in one match.

100. Why `fetch` over form submission?
- Short: Asynchronous UX and JSON handling.
- Detailed: `fetch` enables non-blocking requests, easy JSON serialization, and dynamic rendering without full page reloads; it's ideal for interactive tooling.

101. Why persistence client-side (`main.js`) instead of server sessions?
- Short: Simpler, no backend changes, persists across restarts easily.
- Detailed: `localStorage` avoids server storage complexity and scales per user/browser; server storage would require API, backend persistence, and session handling changes.

102. Why JSON responses instead of rendered HTML?
- Short: Decouples rendering and allows rich client-side rendering.
- Detailed: JSON enables the frontend to render tokens, tables, and trees dynamically and reuse the same backend for other clients or programmatic access.

103. Why `renderParserOutput` auto-jumps to errors tab?
- Short: User-centric: prioritize showing errors.
- Detailed: If parsing yields errors, jumping to errors tab helps users address problems quickly; it improves usability during debugging.

104. Purpose of `updateErrorBadge()`?
- Short: Show error count next to Error Report tab.
- Detailed: Updates a small UI badge indicating number of errors for quick awareness; toggles visibility based on count.

105. Why use `escHtml()` throughout?
- Short: Prevent XSS and preserve literal display.
- Detailed: Escaping ensures lexemes and messages don't inject HTML into the page and appear exactly as source text.


### Teacher-Level deep answers — Answers

106. Time complexity of tokenizer's `finditer()`?
- Short: O(n) where n is input length (regex engine dependent).
- Detailed: The loop advances through input by matches; each match consumes characters; worst-case depends on regex engine backtracking but typical perf is linear in input size for well-formed patterns.

107. Memory complexity of storing tokens?
- Short: O(t) tokens; in practice O(n) where n is input length.
- Detailed: Each token stores lexeme and metadata; for large files memory is proportional to number of tokens which is bounded by characters; persistence adds further storage concerns.

108. How does error recovery affect correctness?
- Short: It improves robustness at expense of potentially missing dependent errors.
- Detailed: Skipping to sync points allows parsing to continue and find more errors, but can mask cascading errors or misinterpret context leading to spurious diagnostics.

109. Alternative parser architectures?
- Short: Parser generators (Yacc/Bison), table-driven LR/LALR, or Pratt parsers.
- Detailed: Generator-based LR parsers handle larger grammars and provide automatic conflict resolution; Pratt or precedence parsers simplify expression parsing; table-driven systems are heavier but robust for complex grammars.

110. Limitations regarding Unicode?
- Short: Regex patterns assume ASCII-like tokens; Unicode identifiers not supported.
- Detailed: Identifier regex `[A-Za-z_]` limits to ASCII letters; supporting Unicode would require `\w` with Unicode flags or explicit ranges and tokenizer updates.

111. Integrate semantic analysis (type checking)?
- Short: Add a semantic pass that walks parse tree and checks types using `Symbol` table.
- Detailed: After parsing, traverse the `TreeNode` AST, infer types for expressions, validate operators against types, and annotate symbol table; errors are recorded similarly to syntax errors.

112. Support larger language/modules?
- Short: Modularize parser, use proper AST, and add module-level symbol tables.
- Detailed: Split grammar across modules, add import/resolution passes, use namespaces and multiple symbol tables, adopt incremental parsing and caching for performance.

113. Make parser incremental?
- Short: Reparse only affected functions/regions using change ranges and incremental token reuse.
- Detailed: Track source edit ranges, map tokens to positions, and re-run parsing only for affected nodes; requires AST persistence and careful dependency tracking.

114. Implement operator precedence parsing?
- Short: Use Pratt parser or grammar refactor to expression precedence.
- Detailed: Either implement precedence climbing or Pratt/Top-down operator-precedence methods for expressions so the parser can correctly parse binary operator precedence without excessive grammar rules.

115. Benchmarking lexer/parser performance?
- Short: Use timed runs with large synthetic files and measure CPU and memory.
- Detailed: Create large benchmarks, use `timeit` or profiling, measure throughput (chars/sec), memory usage, and identify hotspots; optimize regex patterns or convert to DFA if necessary.

---

## 7. Important Viva Cheat Sheet — 30 Most Important Questions (One-line answers)

1. Where is the scanner UI defined? — `templates/scanner.html`.
2. Which function tokenizes input? — `tokenize()` in `lexer.py`.
3. How are tokens represented? — Dicts: `{'type','lexeme','line'}`.
4. Master regex variable name? — `MASTER_PATTERN` in `lexer.py`.
5. Parser entry point? — `Parser.parse_program()`.
6. Parse tree node class? — `TreeNode` in `parser_engine.py`.
7. Symbol table entry class? — `Symbol` in `parser_engine.py`.
8. Where are parsing errors stored? — `Parser.errors` as `ParseError` objects.
9. How is UI state persisted? — Browser `localStorage` keys `wpp_scanner_state`/`wpp_parser_state`.
10. How are files uploaded? — Hidden `<input type="file">` + `FileReader` in `main.js`.
11. How does front-end call APIs? — `fetch('/api/scan')` and `fetch('/api/parse')`.
12. What is returned by `/api/scan`? — `{tokens, summary, line_dist, keyword_stats}`.
13. What is returned by `/api/parse`? — `{parse_tree, symbol_table, errors, summary, tokens, line_analysis}`.
14. How are comments treated by parser? — Filtered out before parsing.
15. What regex flag is used for multi-line comments? — `re.DOTALL`.
16. Why use set for keywords? — O(1) membership checks.
17. How are operators prioritized? — Order token patterns longest-first.
18. How is XSS avoided in UI? — `escHtml()` escapes output.
19. How often is code persisted during typing? — Debounced at 500ms.
20. Big result persisted limit? — 500 KB threshold fallback.
21. How are active parser tabs saved? — `activeTab` in parser state.
22. Where are samples defined? — `static/js/main.js` constants `SAMPLE_SCANNER`/`SAMPLE_PARSER`.
23. How are missing semicolons detected? — Parser checks and records `ParseError` in `parse_declaration`/assignments.
24. How are increment/decrement handled? — Special-case operators in `parse_assignment()`.
25. Where is `expect()` implemented? — In `Parser` class.
26. What synchronization method for recovery? — `skip_to()` function.
27. What pattern handles strings? — `"(?:[^"\\]|\\.)*"` in `TOKEN_PATTERNS`.
28. How are floats distinguished from ints? — Float pattern `\d+\.\d+` placed before integer pattern.
29. How are token categories summarized? — `_build_summary()` counts types.
30. Why JSON API? — Decouples backend processing from frontend rendering.

---

### Last-minute revision notes
- Understand the data flow end-to-end: textarea → fetch → backend (`tokenize`/`parse_program`) → JSON → renderers.
- Rehearse how `tokenize()` updates `line_number` with `value.count('\n')` — critical for line numbers.
- Remember `TOKEN_PATTERNS` order and `MASTER_PATTERN` named groups for token identification.
- Know `Parser` helpers: `current()`, `peek()`, `advance()`, `expect()`, `skip_to()` and why they matter for error recovery.
- Be ready to explain `localStorage` keys and why persistence is client-side.
- Practice explaining a `ParseError` example and how the UI presents it.
- Be prepared to discuss complexity and improvements: DFA-based lexer, parser generator, semantic pass, Unicode support.

---

*Prepared from the repository files: `app.py`, `lexer.py`, `parser_engine.py`, `templates/*`, `static/js/*`. Focus is on the Scanner, Lexical Analyzer, and Parser code as requested.*
