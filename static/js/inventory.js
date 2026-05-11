/* static/js/inventory.js — Inventory insights page */

function badge(text, type) {
  return `<span class="badge badge-${type}">${text}</span>`;
}

function renderLowStock(rows) {
  const tbody = document.getElementById('low-stock-tbody');
  if (!tbody) return;
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="text-center py-8 text-gray-600">✅ No low-stock alerts</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(r => `
    <tr class="table-tr hover:bg-white/[0.02] transition-colors">
      <td class="table-td">${r.Store_ID}</td>
      <td class="table-td font-medium text-gray-200">${r.Product_ID.replace(/_/g,' ')}</td>
      <td class="table-td">${r.Category}</td>
      <td class="table-td font-mono text-rose-400">${r.Inventory_Level}</td>
      <td class="table-td font-mono">${r.Demand_Forecast}</td>
      <td class="table-td">${badge(r.stockout_risk + ' units', 'rose')}</td>
    </tr>
  `).join('');
}

function renderOverstock(rows) {
  const tbody = document.getElementById('overstock-tbody');
  if (!tbody) return;
  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="text-center py-8 text-gray-600">✅ No overstock alerts</td></tr>';
    return;
  }
  tbody.innerHTML = rows.map(r => `
    <tr class="table-tr hover:bg-white/[0.02] transition-colors">
      <td class="table-td">${r.Store_ID}</td>
      <td class="table-td font-medium text-gray-200">${r.Product_ID.replace(/_/g,' ')}</td>
      <td class="table-td">${r.Category}</td>
      <td class="table-td font-mono text-amber-400">${r.Inventory_Level}</td>
      <td class="table-td font-mono">${r.Demand_Forecast}</td>
      <td class="table-td">${badge('+' + r.stockout_risk + ' units', 'amber')}</td>
    </tr>
  `).join('');
}

function renderReorderCards(suggestions) {
  const container = document.getElementById('reorder-cards');
  if (!container) return;
  if (!suggestions.length) {
    container.innerHTML = '<p class="col-span-3 text-center text-gray-600 py-8">✅ No reorder needed</p>';
    return;
  }
  container.innerHTML = suggestions.map(s => `
    <div class="glass hover-glow rounded-2xl p-5 border border-brand-500/20 hover:border-brand-500/40
                transition-all duration-200 group">
      <div class="flex items-start justify-between mb-3">
        <div>
          <p class="text-sm font-semibold text-white">${s.product.replace(/_/g,' ')}</p>
          <p class="text-xs text-gray-500 mt-0.5">${s.store} · ${s.category}</p>
        </div>
        <span class="badge badge-blue">${s.category}</span>
      </div>
      <div class="space-y-2">
        <div class="flex justify-between text-xs">
          <span class="text-gray-500">Current Stock</span>
          <span class="text-gray-300 font-mono">${s.current_inv} units</span>
        </div>
        <div class="flex justify-between text-xs">
          <span class="text-gray-500">Demand Forecast</span>
          <span class="text-gray-300 font-mono">${s.forecast} units</span>
        </div>
        <div class="mt-3 pt-3 border-t border-white/5 flex justify-between items-center">
          <span class="text-xs text-gray-500">Suggested Order</span>
          <span class="text-lg font-bold text-brand-400">+${s.reorder_qty} <span class="text-xs font-normal text-gray-500">units</span></span>
        </div>
      </div>
    </div>
  `).join('');
}

function updateHealthBar(pct) {
  const bar   = document.getElementById('health-bar');
  const label = document.getElementById('health-pct-label');
  if (bar)   setTimeout(() => { bar.style.width = pct + '%'; }, 100);
  if (label) label.textContent = pct + '%';
}

async function loadInventory() {
  try {
    const res  = await fetch('/api/inventory-data');
    const data = await res.json();

    if (data.error) { console.error(data.error); return; }

    // KPI cards
    document.getElementById('inv-health-pct') && (document.getElementById('inv-health-pct').textContent  = data.health_pct + '%');
    document.getElementById('inv-total-skus') && (document.getElementById('inv-total-skus').textContent  = data.total_skus.toLocaleString());
    document.getElementById('inv-low-count')  && (document.getElementById('inv-low-count').textContent   = data.low_stock_count.toLocaleString());
    document.getElementById('inv-over-count') && (document.getElementById('inv-over-count').textContent  = data.overstock_count.toLocaleString());

    updateHealthBar(data.health_pct);
    renderLowStock(data.low_stock);
    renderOverstock(data.overstock);
    renderReorderCards(data.reorder_suggestions);
  } catch (err) {
    console.error('Inventory load error:', err);
  }
}

document.addEventListener('DOMContentLoaded', loadInventory);
