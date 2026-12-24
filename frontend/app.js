const $ = (id) => document.getElementById(id);
let file;

// textContent everywhere, so CSV contents can't inject HTML
function el(tag, text, parent) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (parent) parent.appendChild(node);
  return node;
}

function table(rows, parent) {
  if (!rows.length) return el('p', 'No matching rows.', parent);
  const t = el('table', undefined, parent);
  const head = el('tr', undefined, t);
  Object.keys(rows[0]).forEach(k => el('th', k, head));
  rows.forEach(r => {
    const tr = el('tr', undefined, t);
    Object.values(r).forEach(v => el('td', v ?? '', tr));
  });
}

async function post(url, extra = {}) {
  const body = new FormData();
  body.append('file', file);
  Object.entries(extra).forEach(([k, v]) => body.append(k, v));
  const res = await fetch(url, { method: 'POST', body });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail);
  return data;
}

let cases = [];

function plot(chart, parent) {
  if (!chart || !window.Plotly) return;
  Plotly.newPlot(el('div', undefined, parent), [chart],
    { height: 230, margin: { t: 10, r: 10, l: 45 }, xaxis: { type: 'category' } }, { responsive: true });
}

function proof(code, rows, parent) {
  const d = el('details', undefined, parent);
  el('summary', 'Show proof', d);
  el('pre', code, d);
  table(rows, d);
}

async function open_file(chosen) {
  if (!chosen) return;
  file = chosen;
  $('cases').replaceChildren();
  $('log').replaceChildren();
  $('report').hidden = true;
  $('q').disabled = $('ask').disabled = true;
  $('status').textContent = 'Investigating…';
  try {
    const data = await post('/api/investigate');
    cases = data.cases;
    $('status').textContent = `${file.name}: ${data.rows} rows checked, ${cases.length} case(s). Click one to open it.`;
    cases.forEach(c => {
      const box = el('details', undefined, $('cases'));
      box.className = 'case';
      el('b', c.title, el('summary', undefined, box));
      let drawn = false;
      // draw on first open, so the chart gets the right width
      box.ontoggle = () => {
        if (!box.open || drawn) return;
        drawn = true;
        plot(c.chart, box);
        proof(c.code, c.rows, box);
        const done = el('button', 'Close case', box);
        done.onclick = () => { box.classList.add('closed'); box.open = false; };
      };
    });
    $('report').hidden = false;
    $('q').disabled = $('ask').disabled = false;
    el('p', 'File loaded. What do you want to know?', $('log'));
  } catch (err) {
    $('status').textContent = err.message;
  }
}

$('file').onchange = (e) => open_file(e.target.files[0]);
$('drop').ondragover = (e) => { e.preventDefault(); $('drop').classList.add('over'); };
$('drop').ondragleave = () => $('drop').classList.remove('over');
$('drop').ondrop = (e) => {
  e.preventDefault();
  $('drop').classList.remove('over');
  open_file(e.dataTransfer.files[0]);
};

$('report').onclick = () => {
  const text = `# Case report: ${file.name}\n\n` +
    cases.map(c => `## ${c.title}\n\nProof: \`${c.code}\`\n`).join('\n');
  const a = el('a');
  a.href = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }));
  a.download = 'case-report.md';
  a.click();
  URL.revokeObjectURL(a.href);
};

$('chat').onsubmit = async (e) => {
  e.preventDefault();
  const question = $('q').value;
  $('q').value = '';
  $('ask').disabled = true;
  el('p', question, $('log')).className = 'you';
  const box = el('div', undefined, $('log'));
  box.className = 'bot';
  const reply = el('span', 'Looking into it…', box);
  $('log').scrollTop = $('log').scrollHeight;
  try {
    const data = await post('/api/ask', { question });
    reply.textContent = data.text;
    plot(data.chart, box);
    proof(JSON.stringify(data.plan, null, 2), data.rows, box);
  } catch (err) {
    reply.textContent = err.message;
  }
  $('ask').disabled = false;
  $('log').scrollTop = box.offsetTop - $('log').offsetTop;
};

// Chat history, saved in MySQL by the server
function showTab(history) {
  $('history').hidden = !history;
  $('log').hidden = $('chat').hidden = history;
  $('tabHistory').disabled = history;
  $('tabChat').disabled = !history;
  if (history) listHistory();
}

async function listHistory() {
  const panel = $('history');
  panel.replaceChildren();
  let list;
  try {
    const res = await fetch('/api/history');
    list = await res.json();
    if (!res.ok) throw new Error(list.detail);
  } catch (err) {
    return el('p', err.message, panel);
  }
  panel.replaceChildren();
  if (!list.length) return el('p', 'No saved chats yet.', panel);
  list.forEach(item => {
    const d = el('details', undefined, panel);
    d.className = 'bot';
    el('summary', item.question, d);
    let drawn = false;
    d.ontoggle = () => {
      if (!d.open || drawn) return;
      drawn = true;
      el('small', `${item.file}, ${new Date(item.time).toLocaleString()}`, d);
      el('p', item.text, d);
      plot(item.chart, d);
      proof(JSON.stringify(item.plan, null, 2), item.rows, d);
    };
  });
  const clear = el('button', 'Clear history', panel);
  clear.onclick = async () => {
    await fetch('/api/history', { method: 'DELETE' });
    listHistory();
  };
}

$('tabChat').onclick = () => showTab(false);
$('tabHistory').onclick = () => showTab(true);
showTab(false);
