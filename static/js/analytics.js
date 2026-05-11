/* static/js/analytics.js — Analytics page charts */

const PALETTE = [
  '#6366f1','#a855f7','#06b6d4','#10b981','#f59e0b',
  '#f43f5e','#3b82f6','#84cc16','#fb923c','#e879f9',
];

const baseOpts = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { labels: { color: '#9ca3af', font: { size: 11 } } },
    tooltip: {
      backgroundColor: '#1e1e35', borderColor: 'rgba(255,255,255,0.08)',
      borderWidth: 1, titleColor: '#f9fafb', bodyColor: '#9ca3af', padding: 10,
    },
  },
  scales: {
    x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#6b7280', font: { size: 11 } } },
    y: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#6b7280', font: { size: 11 } } },
  },
};

function mk(id, type, labels, datasets, extraOpts = {}) {
  const ctx = document.getElementById(id);
  if (!ctx) return;
  new Chart(ctx, {
    type,
    data: { labels, datasets },
    options: { ...baseOpts, ...extraOpts },
  });
}

async function loadAnalytics() {
  const loading = document.getElementById('analytics-loading');
  try {
    const res  = await fetch('/api/analytics-data');
    const d    = await res.json();

    if (d.error) { console.error(d.error); return; }

    // Monthly Trend
    mk('monthlyTrendChart', 'line',
      d.month_labels,
      [{
        label: 'Units Sold',
        data: d.monthly_trend,
        borderColor: '#6366f1',
        backgroundColor: 'rgba(99,102,241,0.15)',
        borderWidth: 2.5, fill: true, tension: 0.4,
        pointRadius: 5, pointBackgroundColor: '#6366f1',
        pointBorderColor: '#0f0f1a', pointBorderWidth: 2,
      }],
      { plugins: { ...baseOpts.plugins, legend: { display: false } } }
    );

    // Seasonal Bar
    mk('seasonalChart', 'bar',
      d.seasonal_labels,
      [{
        label: 'Units Sold',
        data: d.seasonal_vals,
        backgroundColor: ['rgba(99,102,241,0.7)','rgba(168,85,247,0.7)',
                          'rgba(6,182,212,0.7)','rgba(16,185,129,0.7)'],
        borderColor:  ['#6366f1','#a855f7','#06b6d4','#10b981'],
        borderWidth: 1.5, borderRadius: 8, borderSkipped: false,
      }],
      { plugins: { ...baseOpts.plugins, legend: { display: false } } }
    );

    // Category Performance
    const catLabels = Object.keys(d.category_perf);
    const catVals   = Object.values(d.category_perf);
    mk('categoryPerfChart', 'bar',
      catLabels,
      [{
        label: 'Units Sold',
        data: catVals,
        backgroundColor: PALETTE.map(c => c + 'bb'),
        borderColor: PALETTE,
        borderWidth: 1.5, borderRadius: 8, borderSkipped: false,
      }],
      { plugins: { ...baseOpts.plugins, legend: { display: false } } }
    );

    // Region Performance
    const regLabels = Object.keys(d.region_perf);
    const regVals   = Object.values(d.region_perf);
    mk('regionPerfChart', 'bar',
      regLabels,
      [{
        label: 'Units Sold',
        data: regVals,
        backgroundColor: ['rgba(99,102,241,0.7)','rgba(168,85,247,0.7)',
                          'rgba(6,182,212,0.7)','rgba(16,185,129,0.7)','rgba(245,158,11,0.7)'],
        borderColor:  ['#6366f1','#a855f7','#06b6d4','#10b981','#f59e0b'],
        borderWidth: 1.5, borderRadius: 8, borderSkipped: false,
      }],
      { indexAxis: 'y', plugins: { ...baseOpts.plugins, legend: { display: false } } }
    );

    // Promotion Impact
    mk('promoChart', 'bar',
      d.promo_labels,
      [{
        label: 'Avg Units Sold',
        data: d.promo_vals,
        backgroundColor: ['rgba(107,114,128,0.6)','rgba(99,102,241,0.7)'],
        borderColor:     ['#6b7280','#6366f1'],
        borderWidth: 1.5, borderRadius: 8, borderSkipped: false,
      }],
      { plugins: { ...baseOpts.plugins, legend: { display: false } } }
    );

    // Weather Impact
    const weatherLabels = Object.keys(d.weather_impact);
    const weatherVals   = Object.values(d.weather_impact);
    mk('weatherChart', 'bar',
      weatherLabels,
      [{
        label: 'Avg Units Sold',
        data: weatherVals,
        backgroundColor: ['rgba(245,158,11,0.7)','rgba(107,114,128,0.6)',
                          'rgba(6,182,212,0.7)','rgba(59,130,246,0.7)','rgba(168,85,247,0.6)'],
        borderColor:     ['#f59e0b','#6b7280','#06b6d4','#3b82f6','#a855f7'],
        borderWidth: 1.5, borderRadius: 8, borderSkipped: false,
      }],
      { plugins: { ...baseOpts.plugins, legend: { display: false } } }
    );

    // Discount Impact
    mk('discountChart', 'line',
      d.disc_labels,
      [{
        label: 'Avg Units Sold',
        data: d.disc_vals,
        borderColor: '#10b981',
        backgroundColor: 'rgba(16,185,129,0.15)',
        borderWidth: 2.5, fill: true, tension: 0.4,
        pointRadius: 5, pointBackgroundColor: '#10b981',
        pointBorderColor: '#0f0f1a', pointBorderWidth: 2,
      }],
      { plugins: { ...baseOpts.plugins, legend: { display: false } } }
    );


  } catch (err) {
    console.error('Analytics load error:', err);
  } finally {
    if (loading) {
      loading.style.opacity = '0';
      setTimeout(() => loading.remove(), 500);
    }
  }
}

document.addEventListener('DOMContentLoaded', loadAnalytics);
