/*
 * ЛР3 (задание 10, вариант 20): разложение 1/(1−x) = Σ xⁿ (|x| < 1) и график Chart.js.
 * Рисуются две кривые в одной системе координат: сумма n членов ряда и значение Math (1 / (1 − x)).
 * Таблица: x, n, F(x), Math F(x), eps = |F(x) − Math F(x)|.
 * Есть подписи осей, легенда, аннотация, анимация построения линий и сохранение графика в PNG.
 */
(function () {
  'use strict';

  var form = document.getElementById('series-form');
  var canvas = document.getElementById('series-canvas');
  if (!form || !canvas) { return; }

  var tbody = document.querySelector('#series-table tbody');
  var status = document.getElementById('series-status');
  var chartStatus = document.getElementById('chart-status');
  var saveButton = document.getElementById('chart-save');
  var chart = null;

  /** Сумма первых n членов ряда: 1 + x + x² + … + x^(n-1). */
  function seriesSum(x, n) {
    var sum = 0;
    var term = 1;
    for (var i = 0; i < n; i += 1) {
      sum += term;
      term *= x;
    }
    return sum;
  }

  /** «Точное» значение через встроенные средства: 1 / (1 − x). */
  function mathValue(x) { return 1 / (1 - x); }

  function buildPoints(n) {
    var rows = [];
    for (var i = -9; i <= 9; i += 1) {
      var x = i / 10;                                // -0.9 … 0.9, |x| < 1
      var f = seriesSum(x, n);
      var m = mathValue(x);
      rows.push({ x: x, n: n, f: f, m: m, eps: Math.abs(f - m) });
    }
    return rows;
  }

  function fillTable(rows) {
    tbody.innerHTML = '';
    rows.forEach(function (row) {
      var tr = document.createElement('tr');
      [row.x.toFixed(1), String(row.n), row.f.toFixed(6), row.m.toFixed(6), row.eps.toExponential(2)].forEach(function (text) {
        var td = document.createElement('td');
        td.className = 'num';
        td.textContent = text;
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
  }

  /* Плагин: белый фон (иначе в PNG фон прозрачный) и аннотация на графике */
  var decorations = {
    id: 'seriesDecorations',
    beforeDraw: function (c) {
      var ctx = c.ctx;
      ctx.save();
      ctx.globalCompositeOperation = 'destination-over';
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, c.width, c.height);
      ctx.restore();
    },
    afterDatasetsDraw: function (c) {
      var area = c.chartArea;
      var ctx = c.ctx;
      var xScale = c.scales.x;
      var yScale = c.scales.y;
      var px = xScale.getPixelForValue(0.9);
      var py = yScale.getPixelForValue(mathValue(0.9));
      ctx.save();
      ctx.fillStyle = '#b3261e';
      ctx.font = '13px Arial, sans-serif';
      ctx.textAlign = 'right';
      ctx.fillText('x → 1: функция неограниченно растёт', Math.min(px, area.right) - 8, Math.max(py, area.top + 14) + 4);
      ctx.beginPath();
      ctx.arc(px, py, 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  };

  function draw(n) {
    var rows = buildPoints(n);
    fillTable(rows);

    if (typeof Chart === 'undefined') {
      status.textContent = 'Библиотека Chart.js не загружена (нет доступа к интернету). Таблица построена, график недоступен.';
      return;
    }
    status.textContent = '';

    var seriesData = rows.map(function (r) { return { x: r.x, y: r.f }; });
    var mathData = rows.map(function (r) { return { x: r.x, y: r.m }; });

    // анимация: точки линии появляются по очереди слева направо
    var total = 1600;
    var delayBetween = total / rows.length;
    var previousY = function (ctx) {
      if (ctx.type !== 'data' || ctx.mode !== 'default' || ctx.dropped) { return 0; }
      ctx.dropped = true;
      return ctx.index === 0
        ? ctx.chart.scales.y.getPixelForValue(0)
        : ctx.chart.getDatasetMeta(ctx.datasetIndex).data[ctx.index - 1].getProps(['y'], true).y;
    };

    if (chart) { chart.destroy(); }
    chart = new Chart(canvas.getContext('2d'), {
      type: 'line',
      data: {
        datasets: [
          { label: 'Сумма ряда F(x), n = ' + n, data: seriesData, borderColor: '#1565c0', backgroundColor: '#1565c0', borderWidth: 2, pointRadius: 3, tension: 0 },
          { label: 'Math: 1 / (1 − x)', data: mathData, borderColor: '#d84315', backgroundColor: '#d84315', borderWidth: 2, borderDash: [6, 4], pointRadius: 0, tension: 0.2 }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: {
          x: { type: 'number', easing: 'linear', duration: delayBetween, from: NaN,
            delay: function (ctx) { if (ctx.type !== 'data' || ctx.xStarted) { return 0; } ctx.xStarted = true; return ctx.index * delayBetween; } },
          y: { type: 'number', easing: 'linear', duration: delayBetween, from: previousY,
            delay: function (ctx) { if (ctx.type !== 'data' || ctx.yStarted) { return 0; } ctx.yStarted = true; return ctx.index * delayBetween; } }
        },
        interaction: { mode: 'nearest', intersect: false },
        parsing: false,
        scales: {
          x: { type: 'linear', min: -1, max: 1, title: { display: true, text: 'x' }, ticks: { stepSize: 0.2 } },
          y: { title: { display: true, text: 'F(x)' }, suggestedMin: 0 }
        },
        plugins: {
          legend: { display: true, position: 'top' },
          title: { display: true, text: 'Ряд Σ xⁿ и функция 1/(1−x), |x| < 1' }
        }
      },
      plugins: [decorations]
    });
  }

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var n = parseInt(document.getElementById('series-n').value, 10);
    if (!(n >= 1 && n <= 60)) {
      status.textContent = 'Введите целое число членов ряда от 1 до 60.';
      return;
    }
    draw(n);
  });

  saveButton.addEventListener('click', function () {
    if (!chart) { chartStatus.textContent = 'Сначала постройте график.'; return; }
    var link = document.createElement('a');
    link.href = canvas.toDataURL('image/png');          // содержимое canvas в виде PNG
    link.download = 'series-chart.png';
    document.body.appendChild(link);
    link.click();
    link.remove();
    chartStatus.textContent = 'Файл series-chart.png сохранён.';
  });

  // Первое построение: таблица сразу, график — когда Chart.js загружен (скрипты defer выполняются по порядку)
  draw(parseInt(document.getElementById('series-n').value, 10) || 10);

  window.LabSeries = { seriesSum: seriesSum, mathValue: mathValue, buildPoints: buildPoints };
}());
