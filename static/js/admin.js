/* ==========================================================================
   admin.js — Admin dashboard chart rendering + live stats polling
   ========================================================================== */

/**
 * Renders a doughnut chart of application statuses on the admin dashboard.
 * @param {{pending:number, approved:number, rejected:number}} stats
 */
function initStatsChart(stats) {
  const canvas = document.getElementById("statsChart");
  if (!canvas || typeof Chart === "undefined") return;

  new Chart(canvas, {
    type: "doughnut",
    data: {
      labels: ["Pending", "Approved", "Rejected"],
      datasets: [
        {
          data: [stats.pending, stats.approved, stats.rejected],
          backgroundColor: ["#f59e0b", "#22c55e", "#ef4444"],
          borderColor: "rgba(15,23,42,0.9)",
          borderWidth: 3,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: "#e2e8f0" },
        },
        title: {
          display: true,
          text: "Application Status Breakdown",
          color: "#e2e8f0",
        },
      },
    },
  });
}

/** Poll /api/stats every 30s and refresh the chart/stat cards live (optional enhancement). */
function pollLiveStats() {
  setInterval(async () => {
    try {
      const res = await fetch("/api/stats");
      if (!res.ok) return;
      const data = await res.json();
      const chart = Chart.getChart("statsChart");
      if (chart) {
        chart.data.datasets[0].data = [data.pending, data.approved, data.rejected];
        chart.update();
      }
    } catch (err) {
      console.warn("Live stats refresh failed:", err);
    }
  }, 30000);
}

document.addEventListener("DOMContentLoaded", () => {
  if (document.getElementById("statsChart")) {
    pollLiveStats();
  }

  // Confirm before destructive delete actions
  document.querySelectorAll('form[action*="delete"]').forEach((form) => {
    form.addEventListener("submit", (e) => {
      if (!confirm("Are you sure you want to delete this record?")) {
        e.preventDefault();
      }
    });
  });
});
