"""
W++ Compiler - Flask Web Application
Phase 1: Lexical Analyzer + Phase 2: Syntax Analyzer
"""

from flask import Flask, render_template, request, jsonify
from lexer import tokenize
from parser_engine import parse_program

app = Flask(__name__)


@app.route('/')
def index():
    """Home page with project info and navigation buttons."""
    return render_template('index.html')


@app.route('/scanner')
def scanner():
    """Lexical Analyzer page."""
    return render_template('scanner.html')


@app.route('/parser')
def parser():
    """Syntax Analyzer page."""
    return render_template('parser.html')


@app.route('/api/scan', methods=['POST'])
def api_scan():
    """
    API endpoint to tokenize source code.
    Input:  JSON { "code": "<source>" }
    Output: JSON with tokens, summary stats, line distribution
    """
    data = request.get_json()
    source_code = data.get('code', '')
    result = tokenize(source_code)
    return jsonify(result)


@app.route('/api/parse', methods=['POST'])
def api_parse():
    """
    API endpoint to parse source code.
    Input:  JSON { "code": "<source>" }
    Output: JSON with parse tree, symbol table, errors, summary
    """
    data = request.get_json()
    source_code = data.get('code', '')
    result = parse_program(source_code)
    return jsonify(result)


if __name__ == '__main__':
    app.run(debug=True, port=5000)
