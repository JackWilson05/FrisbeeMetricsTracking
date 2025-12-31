// main.js - robust frontend logic (no date adapter; uses numeric timestamps)
const state = {
  schema: null,
  username: null,
  chart: null
};

function el(id) { return document.getElementById(id); }

/* ----- schema and UI building ----- */
async function fetchSchema() {
  const res = await fetch('/api/schema');
  if (!res.ok) throw new Error('failed to load schema');
  const json = await res.json();
  return json.categories;
}

function populateCategorySelects(schema) {
  const categories = Object.keys(schema);
  const catSelects = ['category-select', 'remove-category', 'chart-category'];
  catSelects.forEach(id => {
    const sel = el(id);
    sel.innerHTML = '';
    categories.forEach(c => {
      const opt = document.createElement('option');
      opt.value = c;
      opt.textContent = c;
      sel.appendChild(opt);
    });
  });
}

function populateChartMetricSelect(category) {
  const metrics = state.schema[category] || [];
  const sel = el('chart-metric');
  sel.innerHTML = '';
  metrics.forEach(m => {
    const opt = document.createElement('option');
    opt.value = m;
    opt.textContent = m;
    sel.appendChild(opt);
  });
}

function buildMetricFields(category) {
  const container = el('metric-fields');
  container.innerHTML = '';
  const metrics = state.schema[category] || [];
  if (metrics.length === 0) {
    container.textContent = 'No metrics available for this category in template.';
    return;
  }
  metrics.forEach(m => {
    const wrapper = document.createElement('div');
    wrapper.className = 'metric-field';
    const label = document.createElement('label');
    label.textContent = m;
    const input = document.createElement('input');
    if (m.endsWith('mile_time') || m === 'mile_time') {
      input.type = 'text';
      input.placeholder = 'mm:ss';
      input.dataset.metric = m;
    } else {
      input.type = 'number';
      input.step = 'any';
      input.dataset.metric = m;
    }
    wrapper.appendChild(label);
    wrapper.appendChild(input);
    container.appendChild(wrapper);
  });
}

function showMessage(msg) {
  el('user-message').textContent = msg;
}
function showRemoveMsg(m) {
  el('remove-msg').textContent = m;
}

async function loadApp() {
  try {
    state.schema = await fetchSchema();
    populateCategorySelects(state.schema);
    const first = Object.keys(state.schema)[0];
    if (first) {
      el('category-select').value = first;
      el('remove-category').value = first;
      el('chart-category').value = first;
      populateChartMetricSelect(first);
      buildMetricFields(first);
    }
  } catch (e) {
    showMessage('Failed to load schema: ' + e.message);
  }
}

/* ----- event wiring ----- */
el('category-select').addEventListener('change', (e) => {
  buildMetricFields(e.target.value);
});
el('chart-category').addEventListener('change', (e) => {
  populateChartMetricSelect(e.target.value);
});
el('load-user').addEventListener('click', () => {
  const name = el('username').value.trim();
  if (!/^[A-Za-z0-9_]+$/.test(name)) {
    showMessage('Invalid username. Use letters, numbers, underscore only.');
    return;
  }
  state.username = name;
  showMessage(`Username set to '${name}'. (If new, a file will be created.)`);
});

/* ----- add / remove ----- */
el('add-form').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  if (!state.username) { showMessage('Set username first'); return; }
  const category = el('category-select').value;
  const date = el('date-input').value;
  if (!date) { showMessage('Pick a date'); return; }
  const inputs = Array.from(document.querySelectorAll('#metric-fields input'));
  const entry = {};
  inputs.forEach(inp => {
    const key = inp.dataset.metric;
    const val = inp.value.trim();
    if (val === '') return;
    entry[key] = val;
  });
  if (Object.keys(entry).length === 0) {
    showMessage('No metric values entered');
    return;
  }
  const payload = { user: state.username, category, date, entry };
  const res = await fetch('/api/add', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload)
  });
  const j = await res.json();
  if (!res.ok) {
    showMessage('Add failed: ' + (j.error || res.statusText));
  } else {
    showMessage('Added entry.');
    await updateChart();
  }
});

el('remove-btn').addEventListener('click', async () => {
  if (!state.username) { showRemoveMsg('Set username first'); return; }
  const category = el('remove-category').value;
  const date = el('remove-date').value;
  if (!date) { showRemoveMsg('Pick a date to remove'); return; }
  const payload = { user: state.username, category, date };
  const res = await fetch('/api/remove', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload)
  });
  const j = await res.json();
  if (!res.ok) {
    showRemoveMsg('Remove failed: ' + (j.error || res.statusText));
  } else {
    showRemoveMsg('Removed entry.');
    await updateChart();
  }
});

el('update-chart').addEventListener('click', updateChart);

/* ----- helpers ----- */
function dateMsToYYYYMMDD(ms) {
  const d = new Date(ms);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

/* ----- main: updateChart (uses numeric timestamps & linear x-axis) ----- */
async function updateChart() {
  if (!state.username) { showMessage('Set username first'); return; }
  const category = el('chart-category').value;
  const metric = el('chart-metric').value;
  const start = el('start-date').value || undefined;
  const end = el('end-date').value || undefined;
  const q = new URLSearchParams({ user: state.username, category, metric });
  if (start) q.set('start', start);
  if (end) q.set('end', end);

  const res = await fetch('/api/data?' + q.toString());
  const j = await res.json();

  if (!res.ok) {
    showMessage('Failed to load data: ' + (j.error || res.statusText));
    return;
  }

  const data = j.data || [];
  if (!Array.isArray(data) || data.length === 0) {
    // clear existing chart if present
    if (state.chart) { state.chart.destroy(); state.chart = null; }
    showMessage('No data for selected metric/range.');
    return;
  }

  // Convert API dates to numeric ms timestamps for x
  // server returns ISO YYYY-MM-DD which Date.parse handles as UTC midnight
  const points = data.map(pt => ({ x: Date.parse(pt.date), y: pt.value }));

  const isMile = metric.endsWith('mile_time') || metric === 'mile_time';

  const canvas = document.getElementById('chart');

  // destroy existing chart instance safely
  try {
    if (state.chart) { state.chart.destroy(); state.chart = null; }
    if (window.__quickTestChart) { try { window.__quickTestChart.destroy(); } catch(e){} window.__quickTestChart = null; }
  } catch (err) {
    console.warn('Error destroying existing chart (continuing):', err);
  }

  const ctx = canvas.getContext('2d');

  // Build chart using numeric x-values and a linear scale for x
  state.chart = new Chart(ctx, {
    type: 'line',
    data: {
      datasets: [{
        label: metric,
        data: points,
        parsing: false,
        fill: false,
        tension: 0.1,
        pointRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: {
          type: 'linear',
          title: { display: true, text: 'Date' },
          ticks: {
            callback: function(value) {
              // 'value' is numeric ms timestamp
              try {
                return dateMsToYYYYMMDD(value);
              } catch (e) {
                return value;
              }
            }
          }
        },
        y: {
          title: { display: true, text: isMile ? 'mm:ss' : 'Value' },
          ticks: {
            callback: function(value) {
              if (isMile) {
                const mins = Math.floor(value / 60);
                const secs = Math.round(value % 60).toString().padStart(2, '0');
                return `${mins}:${secs}`;
              }
              return value;
            }
          }
        }
      },
      plugins: {
        tooltip: {
          callbacks: {
            label: function(context) {
              const v = context.parsed.y;
              if (isMile) {
                const mins = Math.floor(v / 60);
                const secs = Math.round(v % 60).toString().padStart(2, '0');
                return `${context.dataset.label}: ${mins}:${secs}`;
              }
              return `${context.dataset.label}: ${v}`;
            }
          }
        },
        legend: { display: true }
      }
    }
  });

  // ensure canvas visible height
  canvas.style.height = canvas.style.height || '320px';
}

/* ----- init ----- */
loadApp();
