const test = require('node:test');
const assert = require('node:assert/strict');
const {JSDOM} = require('jsdom');
const fs = require('node:fs');

const app = fs.readFileSync('expense_tracker/static/app.js', 'utf8');

function setup() {
  const html = `
    <form id="expense-form"><input id="expense-id"><input id="amount"><input id="category"><input id="description"><input id="date"><button></button></form>
    <button id="cancel-edit"></button><input id="search"><input id="filter-category"><input id="filter-month"><button id="filter-button"></button><div id="expenses"></div>
    <form id="budget-form"><input id="budget-category"><input id="budget-amount"></form><div id="budgets"></div>
    <input id="chart-month"><button id="chart-button"></button><canvas id="category-chart"></canvas>
    <input id="series-from"><input id="series-to"><button id="series-button"></button><canvas id="series-chart"></canvas>`;
  const dom = new JSDOM(html, {runScripts: 'outside-only'});
  const calls = [];
  const expenses = [];
  const budgets = [];
  let nextId = 1;
  dom.window.fetch = async (url, options = {}) => {
    calls.push({url, options});
    const method = options.method || 'GET';
    let payload = {};
    if (options.body) payload = JSON.parse(options.body);
    let result = [];
    if (url.startsWith('/api/expenses')) {
      if (method === 'POST') expenses.push({...payload, id: nextId++, amount_cents: Math.round(Number(payload.amount) * 100)});
      if (method === 'PUT') {
        const id = Number(url.split('/').pop());
        const index = expenses.findIndex(item => item.id === id);
        expenses[index] = {...payload, id, amount_cents: Math.round(Number(payload.amount) * 100)};
      }
      if (method === 'DELETE') expenses.splice(expenses.findIndex(item => item.id === Number(url.split('/').pop())), 1);
      result = method === 'GET' ? expenses : (expenses.at(-1) || {deleted: true});
    } else if (url.startsWith('/api/budgets')) {
      if (method === 'POST') budgets.push({category: payload.category, amount_cents: Math.round(Number(payload.amount) * 100)});
      result = budgets;
    } else if (url.startsWith('/api/summary')) {
      result = {categories: {Food: {spent_cents: 500}}};
    } else if (url.startsWith('/api/series')) {
      result = [{month: '2024-05', total_cents: 500}];
    }
    return {ok: true, status: 200, json: async () => result};
  };
  const drawn = [];
  dom.window.HTMLCanvasElement.prototype.getContext = () => ({
    clearRect() {}, fillRect(...args) { drawn.push(args); }, fillText() {},
  });
  dom.window.eval(app);
  return {dom, calls, expenses, budgets, drawn};
}

const flush = () => new Promise(resolve => setTimeout(resolve, 0));

test('money conversion and chart rendering are observable', () => {
  const dom = new JSDOM('<canvas></canvas>', {runScripts: 'outside-only'});
  const bars = [];
  dom.window.HTMLCanvasElement.prototype.getContext = () => ({clearRect() {}, fillRect(...args) {bars.push(args);}, fillText() {}});
  dom.window.eval(app);
  assert.equal(dom.window.FinanceUI.money(1234), '12.34');
  dom.window.FinanceUI.drawBars(dom.window.document.querySelector('canvas'), [{label: 'May', value: 100}], 'label', 'value');
  assert.equal(bars.length, 1);
});

test('expense form creates, filters, edits, and deletes an expense', async () => {
  const {dom, calls, expenses} = setup();
  await flush();
  const document = dom.window.document;
  document.getElementById('amount').value = '12.50';
  document.getElementById('category').value = 'Food';
  document.getElementById('description').value = 'Lunch';
  document.getElementById('date').value = '2024-05-02';
  document.getElementById('expense-form').dispatchEvent(new dom.window.Event('submit', {bubbles: true, cancelable: true}));
  await flush();
  assert.equal(expenses.length, 1);
  assert.match(document.getElementById('expenses').textContent, /Lunch/);
  document.getElementById('search').value = 'Lunch';
  document.getElementById('filter-category').value = 'Food';
  document.getElementById('filter-month').value = '2024-05';
  document.getElementById('filter-button').click();
  await flush();
  assert.match(calls.at(-1).url, /search=Lunch&category=Food&month=2024-05/);
  document.querySelector('#expenses button').click();
  assert.equal(document.getElementById('expense-id').value, '1');
  document.getElementById('description').value = 'Dinner';
  document.getElementById('expense-form').dispatchEvent(new dom.window.Event('submit', {bubbles: true, cancelable: true}));
  await flush();
  assert.equal(expenses[0].description, 'Dinner');
  document.querySelector('#expenses button.danger').click();
  await flush();
  assert.equal(expenses.length, 0);
});

test('budget form and both chart controls call APIs and render chart bars', async () => {
  const {dom, calls, drawn} = setup();
  await flush();
  const document = dom.window.document;
  document.getElementById('budget-category').value = 'Food';
  document.getElementById('budget-amount').value = '25';
  document.getElementById('budget-form').dispatchEvent(new dom.window.Event('submit', {bubbles: true, cancelable: true}));
  await flush();
  assert.match(document.getElementById('budgets').textContent, /Food: \$25.00/);
  document.getElementById('chart-month').value = '2024-05';
  document.getElementById('chart-button').click();
  await flush();
  assert.ok(calls.some(call => call.url === '/api/summary?month=2024-05'));
  document.getElementById('series-from').value = '2024-01';
  document.getElementById('series-to').value = '2024-05';
  document.getElementById('series-button').click();
  await flush();
  assert.ok(calls.some(call => call.url === '/api/series?from=2024-01&to=2024-05'));
  assert.equal(drawn.length, 2);
});
