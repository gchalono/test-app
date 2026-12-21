/* UI behavior shared by the browser and Node tests. */
(function (root) {
  const money = cents => (cents / 100).toFixed(2);
  function drawBars(canvas, entries, labelKey, valueKey) {
    if (!canvas || !canvas.getContext) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const max = Math.max(1, ...entries.map(item => item[valueKey] || 0));
    const width = canvas.width / Math.max(entries.length, 1);
    entries.forEach((item, i) => {
      const height = ((item[valueKey] || 0) / max) * (canvas.height - 35);
      ctx.fillStyle = '#187a70';
      ctx.fillRect(i * width + 8, canvas.height - height - 25, Math.max(5, width - 16), height);
      ctx.fillStyle = '#18232d';
      ctx.fillText(String(item[labelKey]), i * width + 4, canvas.height - 6);
    });
  }
  async function start() {
    const byId = id => document.getElementById(id);
    const api = async (url, options) => {
      const response = await fetch(url, options);
      const value = await response.json();
      if (!response.ok) throw new Error(value.error || 'Request failed');
      return value;
    };
    async function loadExpenses() {
      const query = new URLSearchParams();
      if (byId('search').value) query.set('search', byId('search').value);
      if (byId('filter-category').value) query.set('category', byId('filter-category').value);
      if (byId('filter-month').value) query.set('month', byId('filter-month').value);
      const values = await api('/api/expenses?' + query);
      const list = byId('expenses'); list.replaceChildren();
      values.forEach(expense => {
        const article = document.createElement('article');
        const text = document.createElement('span'); text.textContent = `${expense.date} · ${expense.category} · ${expense.description} · $${money(expense.amount_cents)}`;
        const edit = document.createElement('button'); edit.textContent = 'Edit'; edit.onclick = () => {
          byId('expense-id').value = expense.id; byId('amount').value = money(expense.amount_cents); byId('category').value = expense.category; byId('description').value = expense.description; byId('date').value = expense.date;
        };
        const remove = document.createElement('button'); remove.textContent = 'Delete'; remove.className = 'danger'; remove.onclick = async () => { await api('/api/expenses/' + expense.id, {method:'DELETE'}); loadExpenses(); };
        article.append(text, edit, remove); list.append(article);
      });
    }
    async function loadBudgets() {
      const list = byId('budgets'); list.replaceChildren();
      (await api('/api/budgets')).forEach(budget => {
        const article = document.createElement('article'); const text = document.createElement('span'); text.textContent = `${budget.category}: $${money(budget.amount_cents)}`;
        const remove = document.createElement('button'); remove.textContent = 'Delete'; remove.onclick = async () => { await api('/api/budgets/' + encodeURIComponent(budget.category), {method:'DELETE'}); loadBudgets(); };
        article.append(text, remove); list.append(article);
      });
    }
    byId('expense-form').onsubmit = async event => {
      event.preventDefault();
      const id = byId('expense-id').value;
      const payload = {amount:byId('amount').value, category:byId('category').value, description:byId('description').value, date:byId('date').value};
      await api(id ? '/api/expenses/' + id : '/api/expenses', {method:id?'PUT':'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
      byId('expense-form').reset(); byId('expense-id').value=''; loadExpenses();
    };
    byId('cancel-edit').onclick = () => { byId('expense-form').reset(); byId('expense-id').value=''; };
    byId('budget-form').onsubmit = async event => { event.preventDefault(); await api('/api/budgets',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({category:byId('budget-category').value,amount:byId('budget-amount').value})}); event.target.reset(); loadBudgets(); };
    byId('filter-button').onclick = loadExpenses;
    byId('chart-button').onclick = async () => { const data=await api('/api/summary?month='+byId('chart-month').value); drawBars(byId('category-chart'),Object.entries(data.categories).map(([category,v])=>({category,spent_cents:v.spent_cents})),'category','spent_cents'); };
    byId('series-button').onclick = async () => { const data=await api('/api/series?from='+byId('series-from').value+'&to='+byId('series-to').value); drawBars(byId('series-chart'),data,'month','total_cents'); };
    await Promise.all([loadExpenses(),loadBudgets()]);
  }
  root.FinanceUI = {money, drawBars, start};
  if (typeof document !== 'undefined' && document.getElementById('expense-form')) start().catch(error => console.error(error));
})(typeof globalThis !== 'undefined' ? globalThis : window);
