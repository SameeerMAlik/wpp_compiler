/**
 * main.js — Shared utilities for W++ Compiler UI
 */

/* ── Tab switching ───────────────────────────────────────────────── */
document.addEventListener('click', function (e) {
  const tab = e.target.closest('.tab');
  if (!tab) return;

  const bar = tab.closest('.tab-bar');
  const tabId = tab.dataset.tab;
  if (!bar || !tabId) return;

  // Deactivate all tabs in this bar
  bar.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  tab.classList.add('active');

  // Deactivate all content panes that share the same parent
  const container = bar.parentElement;
  container.querySelectorAll('.tab-content').forEach(p => p.classList.remove('active'));
  const pane = document.getElementById(tabId);
  if (pane) pane.classList.add('active');
});

/* ── Clear editor ────────────────────────────────────────────────── */
function clearEditor(id) {
  const el = document.getElementById(id);
  if (el) el.value = '';
}

/* ── Sample code snippets ────────────────────────────────────────── */
const SAMPLE_SCANNER = `// W++ Sample Program — Lexical Analysis Demo
/* Multi-line comment:
   This program demonstrates various token types. */

int main(){
    int x = 10;
    float pi = 3.14;
    char grade = 'A';
    string name = "Alice";

    // Arithmetic
    int result = x + 5;
    int square = x * x;

    // Increment
    x++;

    // Boolean check
    if(x >= 10){
        return 1;
    } else {
        return 0;
    }

    while(x > 0){
        x--;
    }

    return 0;
}`;

const SAMPLE_PARSER = `int main(){
    int a = 5;
    int b = 10;
    float ratio = 0.5;

    a = a + b;

    if(a > 10){
        int c = a * 2;
        c++;
    } else {
        b = b - 1;
    }

    while(b > 0){
        b--;
    }

    return 0;
}`;

function loadSample(page) {
  const code = page === 'scanner' ? SAMPLE_SCANNER : SAMPLE_PARSER;
  const id   = page === 'scanner' ? 'scanner-code' : 'parser-code';
  const el   = document.getElementById(id);
  if (el) el.value = code;
}

/* ── Token type → CSS class ──────────────────────────────────────── */
function tokClass(type) {
  return `tok-badge tok-${type}`;
}

/* ── Friendly type names ─────────────────────────────────────────── */
function friendlyType(t) {
  return {
    KEYWORD:             'Keyword',
    IDENTIFIER:          'Identifier',
    INTEGER_LITERAL:     'Int Literal',
    FLOAT_LITERAL:       'Float Literal',
    STRING_LITERAL:      'String Literal',
    CHAR_LITERAL:        'Char Literal',
    OPERATOR:            'Operator',
    DELIMITER:           'Delimiter',
    SINGLE_LINE_COMMENT: 'Comment (//)',
    MULTI_LINE_COMMENT:  'Comment (/**/)',
    UNKNOWN:             'Unknown',
  }[t] || t;
}

/* ── File upload handling ────────────────────────────────────────── */
const ALLOWED_EXTENSIONS = ['.wpp'];
const MAX_FILE_SIZE = 1 * 1024 * 1024; // 1 MB in bytes

function triggerFileInput(inputId) {
  const fileInput = document.getElementById(inputId);
  if (fileInput) fileInput.click();
}

function isAllowedFileType(filename) {
  const extension = filename.substring(filename.lastIndexOf('.')).toLowerCase();
  return ALLOWED_EXTENSIONS.includes(extension);
}

function handleFileUpload(event, textareaId) {
  const file = event.target.files[0];
  if (!file) return;

  // Validate file extension
  if (!isAllowedFileType(file.name)) {
    alert(`Unsupported file type. Allowed extensions: ${ALLOWED_EXTENSIONS.join(', ')}`);
    return;
  }

  // Validate file size (1 MB limit)
  if (file.size > MAX_FILE_SIZE) {
    alert(`File size exceeds 1 MB limit. Your file: ${(file.size / 1024 / 1024).toFixed(2)} MB`);
    return;
  }

  // Check if file is empty
  if (file.size === 0) {
    alert('File is empty. Please select a file with content.');
    return;
  }

  // Read file using FileReader API
  const reader = new FileReader();
  reader.onload = function(e) {
    try {
      const content = e.target.result;
      const textarea = document.getElementById(textareaId);
      if (textarea) {
        textarea.value = content;
      }
    } catch (err) {
      alert('Error reading file. Please try again.');
    }
  };
  reader.onerror = function() {
    alert('Failed to read file. Please try again.');
  };
  reader.readAsText(file, 'UTF-8');
}

/* ── State persistence helpers ───────────────────────────────────── */
const SCANNER_STATE_KEY = 'wpp_scanner_state';
const PARSER_STATE_KEY  = 'wpp_parser_state';
const MAX_PERSIST_SIZE  = 500 * 1024; // 500 KB limit for stored JSON

function saveState(key, obj) {
  try {
    const json = JSON.stringify(obj);
    if (json.length > MAX_PERSIST_SIZE) {
      // Avoid storing huge payloads; store only minimal (code) as fallback
      const minimal = { code: obj.code || '' };
      localStorage.setItem(key, JSON.stringify(minimal));
      return;
    }
    localStorage.setItem(key, json);
  } catch (err) {
    console.warn('Failed to save state', err);
  }
}

function loadState(key) {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return null;
    return JSON.parse(raw);
  } catch (err) {
    console.warn('Failed to load state', err);
    return null;
  }
}

function debounce(fn, wait) {
  let t = null;
  return function(...args) {
    clearTimeout(t);
    t = setTimeout(() => fn.apply(this, args), wait);
  };
}
