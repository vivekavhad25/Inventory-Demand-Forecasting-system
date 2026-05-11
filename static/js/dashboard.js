/* static/js/dashboard.js — Dashboard charts and KPI population */

const PALETTE = [
  '#6366f1', '#a855f7', '#06b6d4', '#10b981', '#f59e0b',
  '#f43f5e', '#3b82f6', '#84cc16', '#fb923c', '#e879f9',
];

const chartDefaults = {
  color: '#9ca3af',
  plugins: {
    legend: {
      labels: { color: '#9ca3af', font: { size: 11 } },
    },
    tooltip: {
      backgroundColor: '#1e1e35',
      borderColor: 'rgba(255,255,255,0.08)',
      borderWidth: 1,
      titleColor: '#f9fafb',
      bodyColor: '#9ca3af',
      padding: 10,
    },
  },
  scales: {
    x: {
      grid:  { color: 'rgba(255,255,255,0.04)' },
      ticks: { color: '#6b7280', font: { size: 11 } },
    },
    y: {
      grid:  { color: 'rgba(255,255,255,0.04)' },
      ticks: { color: '#6b7280', font: { size: 11 } },
    },
  },
};

function formatNumber(n) {
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + 'M';
  if (n >= 1_000)     return (n / 1_000).toFixed(1) + 'K';
  return n.toString();
}

function animateValue(el, end) {
  const start    = 0;
  const duration = 1200;
  const startTs  = performance.now();
  const step = (ts) => {
    const progress = Math.min((ts - startTs) / duration, 1);
    const val = Math.floor(progress * end);
    el.textContent = formatNumber(val);
    if (progress < 1) requestAnimationFrame(step);
    else el.textContent = formatNumber(end);
  };
  requestAnimationFrame(step);
}

// ── Monthly Sales Line Chart ────────────────────────────────────────────────
function renderMonthlyChart(labels, data) {
  const ctx = document.getElementById('monthlyChart');
  if (!ctx) return;
  new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [{
        label: 'Units Sold',
        data,
        borderColor: '#6366f1',
        backgroundColor: 'rgba(99,102,241,0.12)',
        borderWidth: 2.5,
        fill: true,
        tension: 0.4,
        pointRadius: 4,
        pointBackgroundColor: '#6366f1',
        pointBorderColor: '#0f0f1a',
        pointBorderWidth: 2,
        pointHoverRadius: 6,
      }],
    },
    options: {
      ...chartDefaults,
      responsive: true,
      maintainAspectRatio: false,
      plugins: { ...chartDefaults.plugins, legend: { display: false } },
    },
  });
}

// ── Category Doughnut ───────────────────────────────────────────────────────
function renderCategoryChart(catData) {
  const ctx = document.getElementById('categoryChart');
  if (!ctx) return;
  const labels = Object.keys(catData);
  const values = Object.values(catData);
  new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: PALETTE,
        borderColor: '#0f0f1a',
        borderWidth: 3,
        hoverBorderWidth: 4,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: '70%',
      plugins: {
        legend: { display: false },
        tooltip: chartDefaults.plugins.tooltip,
      },
    },
  });

  // Custom legend
  const legend = document.getElementById('category-legend');
  if (legend) {
    const total = values.reduce((a, b) => a + b, 0);
    legend.innerHTML = labels.map((l, i) => `
      <div class="flex items-center justify-between text-xs">
        <div class="flex items-center gap-2">
          <span class="w-2 h-2 rounded-full flex-shrink-0" style="background:${PALETTE[i]}"></span>
          <span class="text-gray-400">${l}</span>
        </div>
        <span class="text-gray-500">${((values[i]/total)*100).toFixed(1)}%</span>
      </div>
    `).join('');
  }
}

// ── Region Bar Chart ────────────────────────────────────────────────────────
function renderRegionChart(regionData) {
  const ctx = document.getElementById('regionChart');
  if (!ctx) return;
  const labels = Object.keys(regionData);
  const values = Object.values(regionData);
  new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Units Sold',
        data: values,
        backgroundColor: PALETTE.slice(0, labels.length).map(c => c + 'bb'),
        borderColor: PALETTE,
        borderWidth: 1.5,
        borderRadius: 8,
        borderSkipped: false,
      }],
    },
    options: {
      ...chartDefaults,
      responsive: true,
      maintainAspectRatio: false,
      plugins: { ...chartDefaults.plugins, legend: { display: false } },
    },
  });
}

// ── Top Products ────────────────────────────────────────────────────────────
function renderTopProducts(products) {
  const container = document.getElementById('top-products');
  if (!container || !products.length) return;
  const maxUnits = products[0].units;
  container.innerHTML = products.map((p, i) => `
    <div class="flex items-center gap-3 group">
      <span class="w-6 h-6 rounded-lg bg-surface-700 text-xs flex items-center justify-center
                   text-gray-500 font-bold flex-shrink-0">${i + 1}</span>
      <div class="flex-1 min-w-0">
        <div class="flex justify-between text-xs mb-1">
          <span class="text-gray-300 font-medium truncate">${p.product.replace(/_/g,' ')}</span>
          <span class="text-gray-500 flex-shrink-0 ml-2">${formatNumber(p.units)}</span>
        </div>
        <div class="w-full h-1.5 bg-surface-700 rounded-full overflow-hidden">
          <div class="h-full rounded-full transition-all duration-700 ease-out"
               style="width:${(p.units/maxUnits*100).toFixed(1)}%; background:${PALETTE[i]}"></div>
        </div>
      </div>
    </div>
  `).join('');
}

// ── Low Stock Alerts ────────────────────────────────────────────────────────
function renderLowStockAlerts(alerts, count) {
  const badge = document.getElementById('alert-count');
  if (badge) badge.textContent = `${count} alerts`;

  const list = document.getElementById('low-stock-list');
  if (!list) return;
  if (!alerts.length) {
    list.innerHTML = '<p class="text-xs text-gray-600 text-center py-4">✅ No low stock alerts</p>';
    return;
  }
  list.innerHTML = alerts.map(a => `
    <div class="flex items-center justify-between px-3 py-2 rounded-xl bg-rose-500/5
                border border-rose-500/10 hover:bg-rose-500/10 transition-colors">
      <div>
        <p class="text-xs font-medium text-gray-300">${a.Product_ID.replace(/_/g,' ')}</p>
        <p class="text-xs text-gray-600">${a.Store_ID}</p>
      </div>
      <div class="text-right">
        <p class="text-xs text-rose-400 font-semibold">${a.Inventory_Level} / ${a.Demand_Forecast}</p>
        <p class="text-xs text-gray-600">inv / forecast</p>
      </div>
    </div>
  `).join('');
}

// ── Main ────────────────────────────────────────────────────────────────────
async function loadDashboard() {
  try {
    const res  = await fetch('/api/dashboard-data');
    const data = await res.json();

    if (data.error) {
      console.error('Dashboard API error:', data.error);
      return;
    }

    // KPI cards
    animateValue(document.getElementById('total-sales'),     data.total_sales);
    animateValue(document.getElementById('total-inventory'), data.total_inventory);
    document.getElementById('avg-price').textContent = '₹' + data.avg_price.toLocaleString();
    animateValue(document.getElementById('low-stock'),       data.low_stock_count);

    document.getElementById('total-sales-sub')     && (document.getElementById('total-sales-sub').textContent     = 'Across all stores & products');
    document.getElementById('total-inventory-sub') && (document.getElementById('total-inventory-sub').textContent = 'Current stock levels');
    document.getElementById('avg-price-sub')       && (document.getElementById('avg-price-sub').textContent       = 'Average product price');
    document.getElementById('low-stock-sub')       && (document.getElementById('low-stock-sub').textContent       = 'Below demand forecast');

    // Charts
    renderMonthlyChart(data.month_labels, data.monthly_sales);
    renderCategoryChart(data.category_sales);
    renderRegionChart(data.region_sales);
    renderTopProducts(data.top_products);
    renderLowStockAlerts(data.low_stock_alerts, data.low_stock_count);

  } catch (err) {
    console.error('Failed to load dashboard data:', err);
  }
}

document.addEventListener('DOMContentLoaded', loadDashboard);
