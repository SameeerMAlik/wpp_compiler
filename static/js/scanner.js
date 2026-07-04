/**
 * scanner.js — Lexical Analyzer page logic
 * Sends source code to /api/scan and renders the results.
 */

async function runScanner() {
  const code = document.getElementById('scanner-code').value.trim();
  if (!code) {
    alert('Please enter some W++ source code first.');
    return;
  }

  // Show loading, hide old output
  document.getElementById('scanner-output').style.display  = 'none';
  document.getElementById('scanner-loading').style.display = 'flex';

  try {
    const resp = await fetch('/api/scan', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ code }),
    });
    const data = await resp.json();
    renderScannerOutput(data);
  } catch (err) {
    alert('Error communicating with scanner: ' + err.message);
  } finally {
    document.getElementById('scanner-loading').style.display = 'none';
  }
}

/* ── Render full scanner output ──────────────────────────────────── */
function renderScannerOutput(data) {
  renderSummaryCards(data.summary);
  renderTokenTable(data.tokens);
  renderKeywordStats(data.keyword_stats);
  renderCategoryBreakdown(data.summary);
  renderLineDist(data.line_dist);

  document.getElementById('scanner-output').style.display = 'block';
  // Persist latest scan result and visibility
  try {
    const state = loadState(SCANNER_STATE_KEY) || {};
    state.code = document.getElementById('scanner-code').value || '';
    state.lastScanResult = data;
    state.outputVisible = true;
    saveState(SCANNER_STATE_KEY, state);
  } catch (err) {
    console.warn('Failed to persist scanner result', err);
  }
}

/* ── Summary cards ───────────────────────────────────────────────── */
function renderSummaryCards(s) {
  const cards = [
    { val: s.total      || 0, label: 'Total Tokens',  cls: 'sum-blue'   },
    { val: s.keywords   || 0, label: 'Keywords',       cls: 'sum-purple' },
    { val: s.identifiers|| 0, label: 'Identifiers',    cls: 'sum-blue'   },
    { val: s.literals   || 0, label: 'Literals',       cls: 'sum-green'  },
    { val: s.operators  || 0, label: 'Operators',      cls: 'sum-orange' },
    { val: s.delimiters || 0, label: 'Delimiters',     cls: 'sum-purple' },
    { val: s.comments   || 0, label: 'Comments',       cls: 'sum-green'  },
    { val: s.unknown    || 0, label: 'Unknown',        cls: 'sum-red'    },
  ];

  document.getElementById('summary-cards').innerHTML = cards.map(c => `
    <div class="sum-card ${c.cls}">
      <div class="sum-val">${c.val}</div>
      <div class="sum-label">${c.label}</div>
    </div>
  `).join('');
}

/* ── Token table ─────────────────────────────────────────────────── */
function renderTokenTable(tokens) {
  const tbody = document.getElementById('token-tbody');
  tbody.innerHTML = tokens.map((tok, i) => `
    <tr>
      <td>${i + 1}</td>
      <td>${escHtml(tok.lexeme)}</td>
      <td><span class="${tokClass(tok.type)}">${friendlyType(tok.type)}</span></td>
      <td>${tok.line}</td>
    </tr>
  `).join('');
}

/* ── Keyword statistics ──────────────────────────────────────────── */
function renderKeywordStats(stats) {
  const el = document.getElementById('keyword-stats');
  const entries = Object.entries(stats).sort((a, b) => b[1] - a[1]);
  if (!entries.length) {
    el.innerHTML = '<p style="color:var(--text-muted);font-size:.82rem;">No keywords found.</p>';
    return;
  }
  el.innerHTML = entries.map(([k, v]) => `
    <div class="stat-row">
      <span class="sk">${k}</span>
      <span class="sv">${v}</span>
    </div>
  `).join('');
}

/* ── Category breakdown ──────────────────────────────────────────── */
function renderCategoryBreakdown(s) {
  const el = document.getElementById('category-breakdown');
  const items = [
    ['Keywords',    s.keywords    || 0, 'var(--accent)'],
    ['Identifiers', s.identifiers || 0, '#0369a1'],
    ['Literals',    s.literals    || 0, 'var(--green)'],
    ['Operators',   s.operators   || 0, 'var(--purple)'],
    ['Delimiters',  s.delimiters  || 0, '#854d0e'],
    ['Comments',    s.comments    || 0, '#64748b'],
  ];
  const total = s.total || 1;
  el.innerHTML = items.map(([label, cnt, color]) => {
    const pct = Math.round((cnt / total) * 100);
    return `
      <div class="stat-row">
        <span class="sk">${label}</span>
        <span style="display:flex;align-items:center;gap:.5rem;">
          <span style="width:80px;height:6px;background:var(--border);border-radius:3px;overflow:hidden;display:inline-block;">
            <span style="display:block;width:${pct}%;height:100%;background:${color};border-radius:3px;"></span>
          </span>
          <span class="sv">${cnt}</span>
        </span>
      </div>
    `;
  }).join('');
}

/* ── Line distribution ───────────────────────────────────────────── */
function renderLineDist(dist) {
  const el = document.getElementById('line-dist');
  const entries = Object.entries(dist)
    .map(([l, c]) => [parseInt(l), c])
    .sort((a, b) => a[0] - b[0]);

  el.innerHTML = entries.map(([l, c]) => `
    <div class="line-chip">
      <span class="lc-no">L${l}</span>
      <span class="lc-ct">${c}</span>
    </div>
  `).join('') || '<span style="color:var(--text-muted);font-size:.82rem;">No tokens.</span>';
}

/* ── Utility ─────────────────────────────────────────────────────── */
function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ── Persistence: save code on input and restore on load ─────────────────
document.addEventListener('DOMContentLoaded', function () {
  const ta = document.getElementById('scanner-code');
  if (!ta) return;

  // Restore state if present
  const state = loadState(SCANNER_STATE_KEY);
  if (state) {
    if (state.code) ta.value = state.code;
    if (state.lastScanResult) {
      try { renderScannerOutput(state.lastScanResult); }
      catch (err) { console.warn('Failed to render saved scanner result', err); }
    }
    if (state.outputVisible && state.lastScanResult) {
      document.getElementById('scanner-output').style.display = 'block';
    }
  }

  // Save code on input (debounced)
  ta.addEventListener('input', debounce(function () {
    try {
      const s = loadState(SCANNER_STATE_KEY) || {};
      s.code = ta.value;
      saveState(SCANNER_STATE_KEY, s);
    } catch (err) { console.warn('Failed to save scanner code', err); }
  }, 500));
});
