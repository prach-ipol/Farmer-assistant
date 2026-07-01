(() => {
  const meta = window.__INITIAL_META__ || {};

  const el = (id) => document.getElementById(id);
  const chip = el("algo-chip");
  const rowCount = el("row-count");
  const statCards = el("stat-cards");

  function prettyLabel(key) {
    const map = {
      N: "N (nitrogen)",
      P: "P (phosphorus)",
      K: "K (potassium)",
      temperature: "Temperature",
      humidity: "Humidity",
      ph: "pH",
      rainfall: "Rainfall",
    };
    return map[key] || key;
  }

  function renderMeta(m) {
    if (m.selected_algorithm) {
      chip.textContent = `${m.selected_algorithm} · ${(m.selected_accuracy * 100).toFixed(2)}% accuracy`;
    } else {
      chip.textContent = "train the model first";
    }
    rowCount.textContent = m.row_count ?? "—";

    statCards.innerHTML = "";
    const feats = m.feature_columns || [];
    const num = m.numeric_summary || {};
    feats.forEach((f) => {
      const s = num[f];
      if (!s) return;
      const div = document.createElement("div");
      div.className = "stat-card";
      div.innerHTML = `<span>${prettyLabel(f)}</span><strong>${s.mean.toFixed(1)}</strong><span>avg (min ${s.min.toFixed(1)} · max ${s.max.toFixed(1)})</span>`;
      statCards.appendChild(div);
    });
  }

  function cropBarChart(ctx, labels, values) {
    const greens = labels.map((_, i) => {
      const t = i / Math.max(labels.length - 1, 1);
      const r = Math.round(45 + t * 40);
      const g = Math.round(120 + t * 80);
      const b = Math.round(70 + t * 30);
      return `rgb(${r},${g},${b})`;
    });
    return new Chart(ctx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Samples",
            data: values,
            backgroundColor: greens,
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { maxRotation: 45, minRotation: 45, font: { size: 10 } } },
          y: { beginAtZero: true },
        },
      },
    });
  }

  function modelBarChart(ctx, labels, values) {
    return new Chart(ctx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Accuracy",
            data: values,
            backgroundColor: "#40916c",
            borderRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (c) => ` ${(c.parsed.y * 100).toFixed(2)}%`,
            },
          },
        },
        scales: {
          y: {
            beginAtZero: true,
            max: 1,
            ticks: { callback: (v) => `${(v * 100).toFixed(0)}%` },
          },
        },
      },
    });
  }

  function rangeChart(ctx, featureCols, numericSummary) {
    const labels = featureCols.map(prettyLabel);
    const mins = featureCols.map((f) => numericSummary[f].min);
    const means = featureCols.map((f) => numericSummary[f].mean);
    const maxs = featureCols.map((f) => numericSummary[f].max);
    return new Chart(ctx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          { label: "Min", data: mins, backgroundColor: "#95d5b2" },
          { label: "Mean", data: means, backgroundColor: "#2d6a4f" },
          { label: "Max", data: maxs, backgroundColor: "#1b4332" },
        ],
      },
      options: {
        responsive: true,
        scales: {
          x: { stacked: false, ticks: { maxRotation: 30, font: { size: 10 } } },
          y: { beginAtZero: true },
        },
      },
    });
  }

  async function loadSummary() {
    let m = meta;
    try {
      const res = await fetch("/api/summary", { credentials: "same-origin" });
      if (res.ok) m = await res.json();
    } catch {
      /* use embedded meta */
    }
    renderMeta(m);

    const crops = m.crops || [];
    const counts = m.crop_counts || {};
    const values = crops.map((c) => counts[c] || 0);

    const comp = m.algorithm_comparison || [];
    const cLabels = comp.map((r) => r.algorithm);
    const cAcc = comp.map((r) => r.accuracy);

    const feats = m.feature_columns || [];
    const num = m.numeric_summary || {};

    const ctx1 = document.getElementById("chartCrops");
    const ctx2 = document.getElementById("chartModels");
    const ctx3 = document.getElementById("chartRanges");
    if (ctx1 && crops.length) cropBarChart(ctx1.getContext("2d"), crops, values);
    if (ctx2 && cLabels.length) modelBarChart(ctx2.getContext("2d"), cLabels, cAcc);
    if (ctx3 && feats.length && Object.keys(num).length)
      rangeChart(ctx3.getContext("2d"), feats, num);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", loadSummary);
  } else {
    loadSummary();
  }
})();
