function renderDeptStaffChart(canvasId) {
  new Chart(document.getElementById(canvasId), {
    type: "bar",
    data: {
      labels: ["CSE", "ECE", "CIVIL", "CHEMICAL", "MECH", "EEE"],
      datasets: [{
        label: "Faculty & Staff",
        data: [84, 52, 38, 30, 46, 42],
        backgroundColor: "#2563eb",
        borderColor: "#38bdf8",
        borderWidth: 1,
        borderRadius: 6
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: "#f8fafc" } } },
      scales: {
        x: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(30,58,138,0.3)" } },
        y: { ticks: { color: "#94a3b8" }, grid: { color: "rgba(30,58,138,0.3)" } }
      }
    }
  });
}

function renderRoleSplitChart(canvasId) {
  new Chart(document.getElementById(canvasId), {
    type: "doughnut",
    data: {
      labels: ["Teaching", "Admin/Tech", "Support", "Executive"],
      datasets: [{
        data: [185, 62, 38, 7],
        backgroundColor: ["#2563eb", "#38bdf8", "#7c3aed", "#10b981"],
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { position: "bottom", labels: { color: "#f8fafc" } } }
    }
  });
}

function logout() {
  localStorage.removeItem("ams_user");
  window.location.href = "login.html";
}