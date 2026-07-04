"""
parser_engine.py — Syntax Analyzer for W++
Performs recursive-descent parsing and builds:
  • Parse tree
  • Symbol table
  • Error list
  • Compilation summary
"""

from lexer import tokenize

# ── Data types recognised in declarations ────────────────────────────────────

DATA_TYPES = {'int', 'float', 'char', 'void', 'string', 'double', 'long'}


# ── Symbol table entry ───────────────────────────────────────────────────────

class Symbol:
    """Represents one row in the symbol table."""

    def __init__(self, name, datatype, scope, value, line):
        self.name     = name
        self.datatype = datatype
        self.scope    = scope
        self.value    = value      # None until an initialiser is seen
        self.line     = line

    def to_dict(self):
        return {
            'name':     self.name,
            'datatype': self.datatype,
            'scope':    self.scope,
            'value':    self.value if self.value is not None else '—',
            'line':     self.line,
        }


# ── Parse-tree node ──────────────────────────────────────────────────────────

class TreeNode:
    """One node in the parse tree."""

    def __init__(self, label, detail=''):
        self.label    = label
        self.detail   = detail   # extra info shown in brackets
        self.children = []

    def add(self, child):
        self.children.append(child)
        return child

    def to_dict(self):
        return {
            'label':    self.label,
            'detail':   self.detail,
            'children': [c.to_dict() for c in self.children],
        }


# ── Error record ─────────────────────────────────────────────────────────────

class ParseError:
    def __init__(self, message, line, location=''):
        self.message  = message
        self.line     = line
        self.location = location

    def to_dict(self):
        return {
            'message':  self.message,
            'line':     self.line,
            'location': self.location,
        }


# ── Parser class ─────────────────────────────────────────────────────────────

class Parser:
    """
    Recursive-descent parser for W++.

    Internally the token list from the lexer is walked with a cursor (`pos`).
    Errors are accumulated and parsing continues (error-recovery mode).
    """

    def __init__(self, tokens):
        # Filter out comments and unknowns for parsing
        self.tokens  = [t for t in tokens
                        if t['type'] not in
                        ('SINGLE_LINE_COMMENT', 'MULTI_LINE_COMMENT',
                         'WHITESPACE', 'UNKNOWN')]
        self.pos     = 0
        self.errors  = []
        self.symbols = {}        # name → Symbol
        self.scope   = 'global'
        self.has_main = False

    # ── Low-level helpers ────────────────────────────────────────────────────

    def current(self):
        """Return current token or a sentinel EOF token."""
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return {'type': 'EOF', 'lexeme': '', 'line': -1}

    def peek(self, offset=1):
        """Look ahead without consuming."""
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return {'type': 'EOF', 'lexeme': '', 'line': -1}

    def advance(self):
        """Consume current token and return it."""
        tok = self.current()
        self.pos += 1
        return tok

    def expect(self, lexeme=None, ttype=None):
        """
        Consume the current token if it matches; otherwise record an error
        and return None (without consuming) so parsing can continue.
        """
        tok = self.current()
        match_lex  = (lexeme is None) or (tok['lexeme'] == lexeme)
        match_type = (ttype  is None) or (tok['type']   == ttype)

        if match_lex and match_type:
            return self.advance()

        # Build a friendly error message
        expected = lexeme if lexeme else ttype
        self.errors.append(ParseError(
            f"Expected '{expected}' but found '{tok['lexeme'] or 'EOF'}'",
            tok['line'],
            f"near '{tok['lexeme']}'"
        ))
        return None

    def is_type(self, tok=None):
        """Return True if tok is a data-type keyword."""
        t = tok or self.current()
        return t['type'] == 'KEYWORD' and t['lexeme'] in DATA_TYPES

    def skip_to(self, *stop_lexemes):
        """Error recovery: skip tokens until one of stop_lexemes is found."""
        while self.current()['type'] != 'EOF':
            if self.current()['lexeme'] in stop_lexemes:
                break
            self.advance()

    # ── Top-level entry ──────────────────────────────────────────────────────

    def parse_program(self):
        """
        parse_program()
        ---------------
        Purpose : Entry point; parses the whole translation unit.
        Input   : (uses self.tokens)
        Output  : TreeNode 'Program' with all top-level children attached.

        Iterates over top-level declarations and the main function until EOF.
        Records an error if no main() function is found.
        """
        root = TreeNode('Program')

        while self.current()['type'] != 'EOF':
            node = self.parse_statement(scope='global')
            if node:
                root.add(node)
            else:
                # Unrecognised token at top level — skip it
                tok = self.current()
                if tok['type'] != 'EOF':
                    self.errors.append(ParseError(
                        f"Unexpected token '{tok['lexeme']}'",
                        tok['line'],
                        'top level'
                    ))
                    self.advance()

        if not self.has_main:
            self.errors.append(ParseError(
                "Missing 'main' function — every W++ program needs int main(){ }",
                -1, 'program'
            ))

        return root

    # ── Statement dispatcher ─────────────────────────────────────────────────

    def parse_statement(self, scope='local'):
        """
        parse_statement()
        -----------------
        Purpose : Decide which production rule to apply for a single statement.
        Input   : scope string ('global' or 'local')
        Output  : TreeNode for the matched statement, or None.

        Looks at the current token and dispatches to the appropriate
        sub-parser (declaration, assignment, if, while, for, return, block).
        """
        tok = self.current()

        # ── Data-type keyword → declaration or function ──────────────────
        if self.is_type():
            # Could be:  int x;   int x = 5;   int main(){ }
            next2 = self.peek(2)   # token after identifier
            if next2['lexeme'] == '(':
                return self.parse_function(scope)
            return self.parse_declaration(scope)

        # ── Control flow ─────────────────────────────────────────────────
        if tok['lexeme'] == 'if':
            return self.parse_if(scope)
        if tok['lexeme'] == 'while':
            return self.parse_while(scope)
        if tok['lexeme'] == 'for':
            return self.parse_for(scope)
        if tok['lexeme'] == 'return':
            return self.parse_return(scope)

        # ── Assignment: identifier followed by = or ++ / -- ─────────────
        if tok['type'] == 'IDENTIFIER':
            nxt = self.peek()
            if nxt['lexeme'] in ('=', '+=', '-=', '*=', '/=', '++', '--'):
                return self.parse_assignment(scope)
            # Function call (not deeply parsed — just consume it)
            if nxt['lexeme'] == '(':
                return self.parse_expr_statement(scope)

        # ── Standalone block ─────────────────────────────────────────────
        if tok['lexeme'] == '{':
            return self.parse_block(scope)

        return None   # caller decides what to do

    # ── Declarations ────────────────────────────────────────────────────────

    def parse_declaration(self, scope='local'):
        """
        parse_declaration()
        -------------------
        Purpose : Parse  type identifier [= expr] ;
        Input   : current position at type keyword
        Output  : TreeNode 'Declaration'

        Validates identifier name, optional initialiser, and trailing semicolon.
        Adds the symbol to the symbol table and reports duplicate definitions.
        """
        node = TreeNode('Declaration')
        type_tok = self.advance()          # consume type
        node.add(TreeNode('Type', type_tok['lexeme']))

        id_tok = self.current()
        # Identifier must start with letter or underscore
        if id_tok['type'] != 'IDENTIFIER':
            self.errors.append(ParseError(
                f"Invalid identifier name '{id_tok['lexeme']}' after type '{type_tok['lexeme']}'",
                id_tok['line'], f"in declaration"
            ))
            self.skip_to(';', '}')
            self.expect(';')
            return node

        if not id_tok['lexeme'][0].isalpha() and id_tok['lexeme'][0] != '_':
            self.errors.append(ParseError(
                f"Identifier '{id_tok['lexeme']}' must start with a letter or underscore",
                id_tok['line'], 'declaration'
            ))

        self.advance()   # consume identifier
        node.add(TreeNode('Identifier', id_tok['lexeme']))

        # Optional initialiser
        init_value = None
        if self.current()['lexeme'] == '=':
            self.advance()    # consume =
            expr_node, val = self.parse_expression()
            node.add(TreeNode('Initializer', '='))
            node.children[-1].add(expr_node)
            init_value = val

        # Semicolon
        if self.current()['lexeme'] != ';':
            self.errors.append(ParseError(
                f"Missing semicolon after declaration of '{id_tok['lexeme']}'",
                id_tok['line'], 'declaration'
            ))
        else:
            self.advance()

        # Add to symbol table
        sym_key = id_tok['lexeme']
        if sym_key in self.symbols:
            self.errors.append(ParseError(
                f"Variable '{sym_key}' already declared",
                id_tok['line'], 'symbol table'
            ))
        else:
            self.symbols[sym_key] = Symbol(
                sym_key, type_tok['lexeme'], scope, init_value, id_tok['line']
            )

        return node

    # ── Assignment ───────────────────────────────────────────────────────────

    def parse_assignment(self, scope='local'):
        """
        parse_assignment()
        ------------------
        Purpose : Parse  identifier (= | += | -= | ++ | --) [expr] ;
        Input   : current position at identifier
        Output  : TreeNode 'Assignment'

        Validates that the left-hand side is a declared identifier and that
        the right-hand expression is syntactically well-formed.
        """
        node = TreeNode('Assignment')
        id_tok = self.advance()   # consume identifier

        # Warn if not in symbol table (undeclared use)
        if id_tok['lexeme'] not in self.symbols:
            self.errors.append(ParseError(
                f"Variable '{id_tok['lexeme']}' used before declaration",
                id_tok['line'], 'assignment'
            ))

        node.add(TreeNode('Identifier', id_tok['lexeme']))

        op_tok = self.current()
        if op_tok['lexeme'] not in ('=', '+=', '-=', '*=', '/=', '++', '--'):
            self.errors.append(ParseError(
                f"Invalid assignment operator '{op_tok['lexeme']}'",
                op_tok['line'], 'assignment'
            ))
            self.skip_to(';', '}')
            self.expect(';')
            return node

        self.advance()   # consume operator
        node.add(TreeNode('Operator', op_tok['lexeme']))

        # Increment / decrement — no RHS
        if op_tok['lexeme'] in ('++', '--'):
            if self.current()['lexeme'] != ';':
                self.errors.append(ParseError(
                    f"Missing semicolon after '{id_tok['lexeme']}{op_tok['lexeme']}'",
                    op_tok['line'], 'assignment'
                ))
            else:
                self.advance()
            # Update symbol value representation
            if id_tok['lexeme'] in self.symbols:
                self.symbols[id_tok['lexeme']].value = op_tok['lexeme']
            return node

        # Normal assignment — expect expression
        expr_node, val = self.parse_expression()
        node.add(expr_node)

        # Update symbol table value
        if id_tok['lexeme'] in self.symbols:
            self.symbols[id_tok['lexeme']].value = val

        if self.current()['lexeme'] != ';':
            self.errors.append(ParseError(
                f"Missing semicolon after assignment to '{id_tok['lexeme']}'",
                id_tok['line'], 'assignment'
            ))
        else:
            self.advance()

        return node

    # ── If / If-Else ─────────────────────────────────────────────────────────

    def parse_if(self, scope='local'):
        """
        parse_if()
        ----------
        Purpose : Parse  if ( condition ) { body } [ else { body } ]
        Input   : current token is 'if'
        Output  : TreeNode 'IfStatement' (with optional ElseBranch child)

        Checks for parentheses around the condition and braces around the body.
        """
        node = TreeNode('IfStatement')
        self.advance()   # consume 'if'

        # Condition
        if self.current()['lexeme'] != '(':
            self.errors.append(ParseError(
                "Missing '(' after 'if'",
                self.current()['line'], 'if statement'
            ))
        else:
            self.advance()

        cond_node, _ = self.parse_expression()
        node.add(TreeNode('Condition')).add(cond_node)

        if self.current()['lexeme'] != ')':
            self.errors.append(ParseError(
                "Missing ')' after if-condition",
                self.current()['line'], 'if statement'
            ))
        else:
            self.advance()

        # Body
        if self.current()['lexeme'] != '{':
            self.errors.append(ParseError(
                "Missing '{' for if-body",
                self.current()['line'], 'if statement'
            ))
        body = self.parse_block(scope)
        node.add(TreeNode('ThenBranch')).add(body)

        # Optional else
        if self.current()['lexeme'] == 'else':
            self.advance()   # consume 'else'
            if self.current()['lexeme'] == 'if':
                else_node = self.parse_if(scope)
            else:
                if self.current()['lexeme'] != '{':
                    self.errors.append(ParseError(
                        "Missing '{' for else-body",
                        self.current()['line'], 'else statement'
                    ))
                else_node = self.parse_block(scope)
            node.add(TreeNode('ElseBranch')).add(else_node)

        return node

    # ── While loop ───────────────────────────────────────────────────────────

    def parse_while(self, scope='local'):
        """
        parse_while()
        -------------
        Purpose : Parse  while ( condition ) { body }
        Input   : current token is 'while'
        Output  : TreeNode 'WhileStatement'

        Validates parentheses and brace structure around condition and body.
        """
        node = TreeNode('WhileStatement')
        self.advance()   # consume 'while'

        if self.current()['lexeme'] != '(':
            self.errors.append(ParseError(
                "Missing '(' after 'while'",
                self.current()['line'], 'while statement'
            ))
        else:
            self.advance()

        cond_node, _ = self.parse_expression()
        node.add(TreeNode('Condition')).add(cond_node)

        if self.current()['lexeme'] != ')':
            self.errors.append(ParseError(
                "Missing ')' after while-condition",
                self.current()['line'], 'while statement'
            ))
        else:
            self.advance()

        if self.current()['lexeme'] != '{':
            self.errors.append(ParseError(
                "Missing '{' for while-body",
                self.current()['line'], 'while statement'
            ))
        body = self.parse_block(scope)
        node.add(TreeNode('Body')).add(body)

        return node

    # ── For loop ─────────────────────────────────────────────────────────────

    def parse_for(self, scope='local'):
        """
        parse_for()
        -----------
        Purpose : Parse  for ( init ; condition ; update ) { body }
        Input   : current token is 'for'
        Output  : TreeNode 'ForStatement'
        """
        node = TreeNode('ForStatement')
        self.advance()   # consume 'for'

        if self.current()['lexeme'] != '(':
            self.errors.append(ParseError(
                "Missing '(' after 'for'",
                self.current()['line'], 'for statement'
            ))
        else:
            self.advance()

        # Init
        init_node = self.parse_statement(scope) or TreeNode('Empty')
        node.add(TreeNode('Init')).add(init_node)

        # Condition
        cond_node, _ = self.parse_expression()
        node.add(TreeNode('Condition')).add(cond_node)
        if self.current()['lexeme'] == ';':
            self.advance()

        # Update
        upd_node, _ = self.parse_expression()
        node.add(TreeNode('Update')).add(upd_node)

        if self.current()['lexeme'] != ')':
            self.errors.append(ParseError(
                "Missing ')' in for-statement",
                self.current()['line'], 'for statement'
            ))
        else:
            self.advance()

        body = self.parse_block(scope)
        node.add(TreeNode('Body')).add(body)
        return node

    # ── Return statement ─────────────────────────────────────────────────────

    def parse_return(self, scope='local'):
        """
        parse_return()
        --------------
        Purpose : Parse  return [expr] ;
        Input   : current token is 'return'
        Output  : TreeNode 'ReturnStatement'
        """
        node = TreeNode('ReturnStatement')
        self.advance()   # consume 'return'

        if self.current()['lexeme'] != ';':
            expr_node, _ = self.parse_expression()
            node.add(expr_node)

        if self.current()['lexeme'] != ';':
            self.errors.append(ParseError(
                "Missing semicolon after return statement",
                self.current()['line'], 'return'
            ))
        else:
            self.advance()

        return node

    # ── Function definition ──────────────────────────────────────────────────

    def parse_function(self, scope='global'):
        """
        parse_function()  (also handles parse_main)
        --------------------------------------------
        Purpose : Parse  type name ( params ) { body }
        Input   : current token at type keyword
        Output  : TreeNode 'FunctionDef' or 'MainFunction'

        Detects the special 'main' function and sets self.has_main.
        Pushes scope to the function name for inner declarations.
        """
        type_tok = self.advance()   # consume type
        name_tok = self.advance()   # consume function name

        is_main = (name_tok['lexeme'] == 'main')
        label   = 'MainFunction' if is_main else 'FunctionDef'
        node    = TreeNode(label, name_tok['lexeme'])

        node.add(TreeNode('ReturnType', type_tok['lexeme']))
        node.add(TreeNode('Name', name_tok['lexeme']))

        # Parameter list
        if self.current()['lexeme'] != '(':
            self.errors.append(ParseError(
                f"Missing '(' in function '{name_tok['lexeme']}'",
                name_tok['line'], 'function definition'
            ))
        else:
            self.advance()

        params_node = TreeNode('Params')
        while self.current()['lexeme'] != ')' and self.current()['type'] != 'EOF':
            if self.is_type():
                pt = self.advance()
                pi = self.advance()
                params_node.add(TreeNode('Param', f"{pt['lexeme']} {pi['lexeme']}"))
                # Add param to symbol table
                pname = pi['lexeme']
                if pname not in self.symbols:
                    self.symbols[pname] = Symbol(
                        pname, pt['lexeme'], name_tok['lexeme'], None, pi['line']
                    )
            if self.current()['lexeme'] == ',':
                self.advance()
            else:
                break
        node.add(params_node)

        if self.current()['lexeme'] != ')':
            self.errors.append(ParseError(
                f"Missing ')' in function '{name_tok['lexeme']}'",
                self.current()['line'], 'function definition'
            ))
        else:
            self.advance()

        if self.current()['lexeme'] != '{':
            self.errors.append(ParseError(
                f"Missing '{{' for function body '{name_tok['lexeme']}'",
                self.current()['line'], 'function definition'
            ))

        old_scope   = self.scope
        self.scope  = name_tok['lexeme']
        body        = self.parse_block(name_tok['lexeme'])
        self.scope  = old_scope

        node.add(body)

        if is_main:
            self.has_main = True

        return node

    # ── Block ────────────────────────────────────────────────────────────────

    def parse_block(self, scope='local'):
        """
        parse_block()
        -------------
        Purpose : Parse  { statement* }
        Input   : current token should be '{'
        Output  : TreeNode 'Block' containing all inner statement nodes

        Reports missing opening/closing braces and delegates each inner
        statement to parse_statement().
        """
        node = TreeNode('Block')

        if self.current()['lexeme'] != '{':
            self.errors.append(ParseError(
                "Missing '{'",
                self.current()['line'], 'block'
            ))
        else:
            self.advance()   # consume '{'

        while self.current()['lexeme'] != '}' and self.current()['type'] != 'EOF':
            stmt = self.parse_statement(scope)
            if stmt:
                node.add(stmt)
            else:
                tok = self.current()
                if tok['type'] != 'EOF' and tok['lexeme'] != '}':
                    self.errors.append(ParseError(
                        f"Unexpected token '{tok['lexeme']}' inside block",
                        tok['line'], 'block'
                    ))
                    self.advance()

        if self.current()['lexeme'] != '}':
            self.errors.append(ParseError(
                "Missing '}'",
                self.current()['line'], 'block'
            ))
        else:
            self.advance()   # consume '}'

        return node

    # ── Expression ───────────────────────────────────────────────────────────

    def parse_expression(self):
        """
        parse_expression()
        ------------------
        Purpose : Parse a (possibly compound) arithmetic or boolean expression.
        Input   : current position at start of expression
        Output  : (TreeNode 'Expression', str value_repr)

        Reads operands and binary operators until a stop token is found.
        Handles nested parentheses recursively.
        """
        node  = TreeNode('Expression')
        parts = []

        STOP = {';', ')', ']', '{', '}', ','}

        while self.current()['type'] != 'EOF':
            tok = self.current()

            if tok['lexeme'] in STOP:
                break

            # Grouped sub-expression
            if tok['lexeme'] == '(':
                self.advance()
                sub, sub_val = self.parse_expression()
                parts.append(sub_val)
                node.add(sub)
                if self.current()['lexeme'] == ')':
                    self.advance()
                else:
                    self.errors.append(ParseError(
                        "Missing ')' in expression",
                        tok['line'], 'expression'
                    ))
                continue

            # Operator
            if tok['type'] == 'OPERATOR':
                node.add(TreeNode('Operator', tok['lexeme']))
                parts.append(tok['lexeme'])
                self.advance()
                continue

            # Literals and identifiers
            if tok['type'] in ('INTEGER_LITERAL', 'FLOAT_LITERAL',
                               'STRING_LITERAL', 'CHAR_LITERAL'):
                node.add(TreeNode('Literal', tok['lexeme']))
                parts.append(tok['lexeme'])
                self.advance()
                continue

            if tok['type'] == 'IDENTIFIER':
                node.add(TreeNode('Identifier', tok['lexeme']))
                parts.append(tok['lexeme'])
                self.advance()
                continue

            # Anything else stops the expression
            break

        value_repr = ' '.join(parts) if parts else None
        return node, value_repr

    # ── Expression statement ─────────────────────────────────────────────────

    def parse_expr_statement(self, scope='local'):
        """
        parse_expr_statement()
        ----------------------
        Purpose : Handle a standalone expression used as a statement (e.g., a
                  function call).  Consumes until semicolon.
        Input   : current token at start of expression
        Output  : TreeNode 'ExpressionStatement'
        """
        node = TreeNode('ExpressionStatement')
        expr, _ = self.parse_expression()
        node.add(expr)

        if self.current()['lexeme'] != ';':
            self.errors.append(ParseError(
                "Missing semicolon after expression statement",
                self.current()['line'], 'expression statement'
            ))
        else:
            self.advance()

        return node


# ── Public entry-point ───────────────────────────────────────────────────────

def parse_program(source_code: str) -> dict:
    """
    parse_program()
    ---------------
    Purpose : Full pipeline: lex → parse → build result dict.
    Input   : source_code string
    Output  : dict with parse_tree, symbol_table, errors, summary, tokens

    Called by the Flask API endpoint /api/parse.
    Runs the lexer first, then feeds the token list to the Parser class.
    """
    lex_result = tokenize(source_code)
    tokens     = lex_result['tokens']

    parser     = Parser(tokens)
    tree_root  = parser.parse_program()

    errors     = [e.to_dict() for e in parser.errors]
    sym_table  = [s.to_dict() for s in parser.symbols.values()]
    tree       = tree_root.to_dict()

    # Build a flat line-by-line analysis list
    line_analysis = _build_line_analysis(source_code, tokens, errors)

    summary = {
        'total_tokens':   len(tokens),
        'total_errors':   len(errors),
        'total_symbols':  len(sym_table),
        'has_main':       parser.has_main,
        'status':         'Success' if len(errors) == 0 else 'Errors Found',
    }

    return {
        'parse_tree':     tree,
        'symbol_table':   sym_table,
        'errors':         errors,
        'summary':        summary,
        'line_analysis':  line_analysis,
        'tokens':         tokens,
        'lex_summary':    lex_result['summary'],
        'keyword_stats':  lex_result['keyword_stats'],
    }


def _build_line_analysis(source_code: str, tokens: list, errors: list) -> list:
    """
    Build a per-line analysis list: each entry contains the source line text,
    line number, the tokens on that line, and any errors on that line.
    """
    lines      = source_code.splitlines()
    error_map  = {}
    for e in errors:
        ln = e['line']
        error_map.setdefault(ln, []).append(e['message'])

    token_map = {}
    for t in tokens:
        token_map.setdefault(t['line'], []).append(t['lexeme'])

    result = []
    for i, text in enumerate(lines, start=1):
        result.append({
            'line':   i,
            'text':   text,
            'tokens': token_map.get(i, []),
            'errors': error_map.get(i, []),
        })
    return result
