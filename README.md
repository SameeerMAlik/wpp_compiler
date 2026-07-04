# W++ Compiler

A web-based compiler front-end for the **W++** programming language, built as a **Compiler Construction** course project. It includes a lexical analyzer (scanner) and a recursive-descent syntax analyzer (parser), wrapped in a Flask web application with an interactive UI.

## Features

### Lexical Analyzer (Phase 1)
- Tokenizes W++ source code into keywords, identifiers, literals, operators, and delimiters
- Supports 13 keywords, 17 operators, and single/multi-line comments
- Returns a token table with line numbers, statistics, and line distribution

### Syntax Analyzer (Phase 2)
- Recursive-descent parser with parse tree visualization
- Symbol table with scope tracking
- Detailed syntax error reporting and compilation summary

## Tech Stack

- **Backend:** Python, Flask
- **Frontend:** HTML, CSS, JavaScript
- **Parser:** Custom lexer + recursive-descent parser

## Project Structure

```
wpp_compiler/
├── app.py              # Flask application & API routes
├── lexer.py            # Lexical analyzer
├── parser_engine.py    # Syntax analyzer
├── requirements.txt    # Python dependencies
├── sample.wpp          # Sample W++ program
├── static/
│   ├── css/style.css
│   └── js/             # Scanner & parser UI logic
└── templates/          # HTML pages
```

## Getting Started

### Prerequisites

- Python 3.8 or higher
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/wpp_compiler.git
cd wpp_compiler

# Create and activate a virtual environment (recommended)
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Run the Application

```bash
python app.py
```

Open your browser and go to: **http://127.0.0.1:5000**

- **Home** — Project overview
- **Scanner** — Lexical analysis (`/scanner`)
- **Parser** — Syntax analysis (`/parser`)

## API Endpoints

| Method | Endpoint     | Description                          |
|--------|--------------|--------------------------------------|
| POST   | `/api/scan`  | Tokenize source code (JSON body)     |
| POST   | `/api/parse` | Parse source code (JSON body)      |

**Request body:**
```json
{
  "code": "int main(){ int x = 10; return x; }"
}
```

## Team

| # | Name                  | Reg. No.  | Role              |
|---|-----------------------|-----------|-------------------|
| 1 | Taha Ahmad            | 23-CS-17  | Lexical Analyzer  |
| 2 | Muhammad Asif Saeed   | 23-CS-55  | Syntax Analyzer   |
| 3 | Muhammad Sameer Ahmed | 23-CS-56 | Parser & UI       |

## Course

**Compiler Construction** — W++ Language Compiler Front-End (Phase 1 & 2)

## License

This project was developed for academic purposes.
