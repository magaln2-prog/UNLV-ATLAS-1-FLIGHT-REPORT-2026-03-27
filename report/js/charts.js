// Draws the report's line charts from the JSON that generate_report.py
// puts in the page's <script id="chart-data"> tag.

const data = JSON.parse(document.getElementById('chart-data').textContent);
const css = getComputedStyle(document.documentElement);
const lineColor = css.getPropertyValue('--line').trim();
const gridColor = css.getPropertyValue('--rule').trim();
const tickColor = css.getPropertyValue('--muted').trim();

const options = {
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  interaction: { mode: 'index', intersect: false },
  plugins: { legend: { display: false } },
  scales: {
    x: {
      ticks: { color: tickColor, maxTicksLimit: 6, maxRotation: 0 },
      grid: { display: false }
    },
    y: {
      ticks: { color: tickColor },
      grid: { color: gridColor }
    }
  }
};

// canvas id -> key in the chart data
['pressure', 'temperature', 'battery', 'cpu', 'humidity', 'altitude'].forEach((id) => {
  new Chart(document.getElementById(id), {
    type: 'line',
    data: {
      labels: data.labels,
      datasets: [{ data: data[id], borderColor: lineColor, borderWidth: 1.5, pointRadius: 0 }]
    },
    options
  });
});
