/* static/js/forecast.js — Forecast result chart rendering */

(function () {
  const ctx = document.getElementById('forecastChart');
  if (!ctx || typeof labels === 'undefined') return;

  // Thin out labels for readability (every N-th label)
  const step = Math.max(1, Math.floor(labels.length / 10));
  const displayLabels = labels.map((l, i) => i % step === 0 ? l.slice(5) : ''); // MM-DD

  // Confidence band datasets (calculated per day)
  const confLowArr  = values.map(val => Math.max(1, Math.floor(val * 0.88)));
  const confHighArr = values.map(val => Math.ceil(val * 1.12));

  new Chart(ctx, {
    type: 'line',
    data: {
      labels: displayLabels,
      datasets: [
        // Confidence band (high)
        {
          label: 'Confidence High',
          data: confHighArr,
          borderColor: 'transparent',
          backgroundColor: 'rgba(99,102,241,0.08)',
          fill: '+1',
          tension: 0,
          pointRadius: 0,
        },
        // Forecast line
        {
          label: 'Predicted Demand',
          data: values,
          borderColor: '#6366f1',
          backgroundColor: 'rgba(99,102,241,0.15)',
          borderWidth: 2.5,
          fill: false,
          tension: 0.35,
          pointRadius: values.length <= 30 ? 3 : 0,
          pointBackgroundColor: '#6366f1',
          pointBorderColor: '#0f0f1a',
          pointBorderWidth: 1.5,
          pointHoverRadius: 5,
        },
        // Confidence band (low)
        {
          label: 'Confidence Low',
          data: confLowArr,
          borderColor: 'transparent',
          backgroundColor: 'rgba(99,102,241,0.08)',
          fill: false,
          tension: 0,
          pointRadius: 0,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          display: true,
          labels: {
            color: '#9ca3af',
            font: { size: 11 },
            filter: item => item.text === 'Predicted Demand',
          },
        },
        tooltip: {
          backgroundColor: '#1e1e35',
          borderColor: 'rgba(255,255,255,0.08)',
          borderWidth: 1,
          titleColor: '#f9fafb',
          bodyColor: '#9ca3af',
          padding: 10,
          callbacks: {
            label: ctx => {
              if (ctx.dataset.label === 'Predicted Demand')
                return ` Demand: ${ctx.parsed.y} units`;
              return null;
            },
            afterBody: (context) => {
              const val = context[0].parsed.y;
              const cLow = Math.max(1, Math.floor(val * 0.88));
              const cHigh = Math.ceil(val * 1.12);
              return [`  Range: ${cLow} – ${cHigh} units`];
            },
          },
        },
      },
      scales: {
        x: {
          grid:  { color: 'rgba(255,255,255,0.04)' },
          ticks: { color: '#6b7280', font: { size: 10 }, maxRotation: 0 },
        },
        y: {
          grid:  { color: 'rgba(255,255,255,0.04)' },
          ticks: { color: '#6b7280', font: { size: 11 } },
          beginAtZero: false,
        },
      },
    },
  });
})();
