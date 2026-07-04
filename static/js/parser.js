/**
 * parser.js — Syntax Analyzer page logic
 * Sends source code to /api/parse and renders all output panels.
 */

async function runParser() {
  const code = document.getElementById('parser-code').value.trim();
  if (!code) {
    alert('Please enter some W++ source code first.');
    return;
  }

  document.getElementById('parser-output').style.display  = 'none';
  document.getElementById('parser-loading').style.display = 'flex';

  try {
    const resp = await fetch('/api/parse', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ code }),
    });
    const data = await resp.json();
    renderParserOutput(data);
  } catch (err) {
    alert('Error communicating with parser: ' + err.message);
  } finally {
    document.getElementById('parser-loading').style.display = 'none';
  }
}

/* ── Master render ───────────────────────────────────────────────── */
function renderParserOutput(data) {
  renderCompileSummary(data.summary);
  renderErrors(data.errors);
  renderSymbolTable(data.symbol_table);
  renderParseTree(data.parse_tree);
  renderLineAnalysis(data.line_analysis);
  renderTokenStream(data.tokens);
  updateErrorBadge(data.errors.length);

  document.getElementById('parser-output').style.display = 'block';

  // Jump to errors tab if there are errors
  if (data.errors.length > 0) switchTab('errors-tab');
  // Persist latest parse result and visibility
  try {
    const state = loadState(PARSER_STATE_KEY) || {};
    state.code = document.getElementById('parser-code').value || '';
    state.lastParseResult = data;
    state.outputVisible = true;
    // Save current active tab
    const activeTab = document.querySelector('.tab-bar .tab.active');
    if (activeTab && activeTab.dataset && activeTab.dataset.tab) state.activeTab = activeTab.dataset.tab;
    saveState(PARSER_STATE_KEY, state);
  } catch (err) {
    console.warn('Failed to persist parser result', err);
  }
}

/* ── Compilation summary ─────────────────────────────────────────── */
function renderCompileSummary(s) {
  const statusCls = s.status === 'Success' ? 'sum-green' : 'sum-red';
  const cards = [
    { val: s.total_tokens,  label: 'Total Tokens',  cls: 'sum-blue'   },
    { val: s.total_symbols, label: 'Symbols',        cls: 'sum-purple' },
    { val: s.total_errors,  label: 'Errors',         cls: s.total_errors ? 'sum-red' : 'sum-green' },
    { val: s.has_main ? '✓' : '✗', label: 'main()',  cls: s.has_main ? 'sum-green' : 'sum-red' },
    { val: s.status,        label: 'Status',         cls: statusCls    },
  ];

  document.getElementById('compile-summary').innerHTML = cards.map(c => `
    <div class="sum-card ${c.cls}">
      <div class="sum-val" style="font-size:${String(c.val).length > 5 ? '1rem' : ''};">${c.val}</div>
      <div class="sum-label">${c.label}</div>
    </div>
  `).join('');
}

/* ── Errors ──────────────────────────────────────────────────────── */
function renderErrors(errors) {
  const el = document.getElementById('error-list');
  if (!errors.length) {
    el.innerHTML = '<div class="success-banner">✓ No errors found — compilation successful!</div>';
    return;
  }
  el.innerHTML = errors.map(e => `
    <div class="error-item">
      <div class="err-header">
        <span class="err-msg">✗ ${escHtml(e.message)}</span>
        <span class="err-line">Line ${e.line === -1 ? 'N/A' : e.line}</span>
      </div>
      <div class="err-loc">${escHtml(e.location || '')}</div>
    </div>
  `).join('');
}

/* ── Symbol table ────────────────────────────────────────────────── */
function renderSymbolTable(symbols) {
  const tbody = document.getElementById('symbol-tbody');
  if (!symbols.length) {
    tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--text-muted);">No symbols declared.</td></tr>';
    return;
  }
  tbody.innerHTML = symbols.map(s => `
    <tr>
      <td>${escHtml(s.name)}</td>
      <td><span class="tok-badge tok-KEYWORD">${s.datatype}</span></td>
      <td>${escHtml(s.scope)}</td>
      <td>${escHtml(String(s.value))}</td>
      <td>${s.line}</td>
    </tr>
  `).join('');
}

/* ── Parse Tree ──────────────────────────────────────────────────── */
function renderParseTree(root) {
  const el = document.getElementById('parse-tree');
  el.innerHTML = buildTreeHtml(root, 0);
}

function buildTreeHtml(node, depth) {
  if (!node) return '';
  const detail  = node.detail ? `<span class="tn-detail">(${escHtml(node.detail)})</span>` : '';
  const label   = `<span class="tn-label">${escHtml(node.label)}</span>`;
  const children = node.children && node.children.length
    ? `<div class="tree-children">${node.children.map(c => buildTreeHtml(c, depth + 1)).join('')}</div>`
    : '';
  return `<div class="tree-node">${label}${detail}${children}</div>`;
}

/* ── Line Analysis ───────────────────────────────────────────────── */
function renderLineAnalysis(lines) {
  const el = document.getElementById('line-analysis');
  el.innerHTML = lines.map(l => {
    const hasErr = l.errors.length > 0;
    const errHtml = l.errors.map(e => `<div class="la-err-msg">⚠ ${escHtml(e)}</div>`).join('');
    return `
      <div class="la-row ${hasErr ? 'has-error' : ''}">
        <span class="la-line">${l.line}</span>
        <div style="flex:1;">
          <div class="la-code">${escHtml(l.text || '')}</div>
          ${errHtml}
        </div>
      </div>
    `;
  }).join('') || '<p style="color:var(--text-muted);">No source lines.</p>';
}

/* ── Token stream (in parser tab) ────────────────────────────────── */
function renderTokenStream(tokens) {
  const tbody = document.getElementById('parser-token-tbody');
  if (!tokens || !tokens.length) {
    tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;color:var(--text-muted);">No tokens.</td></tr>';
    return;
  }
  tbody.innerHTML = tokens.map((tok, i) => `
    <tr>
      <td>${i + 1}</td>
      <td>${escHtml(tok.lexeme)}</td>
      <td><span class="${tokClass(tok.type)}">${friendlyType(tok.type)}</span></td>
      <td>${tok.line}</td>
    </tr>
  `).join('');
}

/* ── Error badge ─────────────────────────────────────────────────── */
function updateErrorBadge(count) {
  const b = document.getElementById('err-badge');
  if (count > 0) { b.textContent = count; b.style.display = 'inline-block'; }
  else           { b.style.display = 'none'; }
}

/* ── Tab helper ──────────────────────────────────────────────────── */
function switchTab(id) {
  document.querySelectorAll('.tab').forEach(t => {
    t.classList.toggle('active', t.dataset.tab === id);
  });
  document.querySelectorAll('.tab-content').forEach(p => {
    p.classList.toggle('active', p.id === id);
  });
}

/* ── Utility ─────────────────────────────────────────────────────── */
function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ── Persistence: save code on input, active tab, and restore on load ─────
document.addEventListener('DOMContentLoaded', function () {
  const ta = document.getElementById('parser-code');
  if (!ta) return;

  // Restore saved state
  const state = loadState(PARSER_STATE_KEY);
  if (state) {
    if (state.code) ta.value = state.code;
    if (state.lastParseResult) {
      try { renderParserOutput(state.lastParseResult); }
      catch (err) { console.warn('Failed to render saved parser result', err); }
    }
    if (state.activeTab) {
      try { switchTab(state.activeTab); } catch (e) { /* ignore */ }
    }
    if (state.outputVisible && state.lastParseResult) {
      document.getElementById('parser-output').style.display = 'block';
    }
  }

  // Save code on input (debounced)
  ta.addEventListener('input', debounce(function () {
    try {
      const s = loadState(PARSER_STATE_KEY) || {};
      s.code = ta.value;
      saveState(PARSER_STATE_KEY, s);
    } catch (err) { console.warn('Failed to save parser code', err); }
  }, 500));

  // Track active tab changes inside parser page
  const bar = document.querySelector('.tab-bar');
  if (bar) {
    bar.addEventListener('click', function (e) {
      const tab = e.target.closest('.tab');
      if (!tab) return;
      // Save active tab id
      try {
        const s = loadState(PARSER_STATE_KEY) || {};
        s.activeTab = tab.dataset.tab;
        saveState(PARSER_STATE_KEY, s);
      } catch (err) { console.warn('Failed to save active tab', err); }
    });
  }
});
