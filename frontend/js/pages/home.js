// Trang Dashboard: tổng hợp thống kê Task cho dự án người dùng tham gia.
const healthStatus = document.getElementById("health-status");
const dashboardProject = document.getElementById("dashboard-project");
const dashboardRefresh = document.getElementById("dashboard-refresh");
const dashboardMessage = document.getElementById("dashboard-message");
const dashboardContent = document.getElementById("dashboard-content");
const dashboardLoginPrompt = document.getElementById("dashboard-login-prompt");
const dashboardChartError = document.getElementById("dashboard-chart-error");
const dueSoonList = document.getElementById("due-soon-list");
const dueSoonEmpty = document.getElementById("due-soon-empty");

const taskStatusLabels = {
  todo: "Cần làm",
  in_progress: "Đang làm",
  done: "Hoàn thành",
  cancelled: "Đã hủy"
};
const taskStatusColors = ["#64748b", "#2563eb", "#16a34a", "#94a3b8"];
let statusChart = null;
let memberChart = null;
let dashboardRequestId = 0;

async function checkHealth() {
  healthStatus.className = "status status-loading";
  healthStatus.textContent = "Đang kiểm tra kết nối Backend...";

  try {
    const response = await api.get("/health");
    const state = response && response.data ? response.data.status : null;
    healthStatus.className = "status status-ok";
    healthStatus.textContent = "✅ Backend kết nối thành công" + (state ? " · " + state : "");
  } catch (error) {
    healthStatus.className = "status status-error";
    healthStatus.textContent = "❌ Chưa kết nối được Backend: " + error.message;
  }
}

function showDashboardMessage(message, type = "loading") {
  dashboardMessage.className = "status status-" + type;
  dashboardMessage.textContent = message;
  dashboardMessage.hidden = !message;
}

function renderCharts(data) {
  if (typeof Chart === "undefined") {
    dashboardChartError.hidden = false;
    return;
  }
  dashboardChartError.hidden = true;
  if (statusChart) statusChart.destroy();
  if (memberChart) memberChart.destroy();

  const statuses = Object.keys(taskStatusLabels);
  statusChart = new Chart(document.getElementById("status-chart"), {
    type: "doughnut",
    data: {
      labels: statuses.map((status) => taskStatusLabels[status]),
      datasets: [{
        data: statuses.map((status) => data.tasks_by_status[status] || 0),
        backgroundColor: taskStatusColors,
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "bottom" } }
    }
  });

  const members = data.tasks_by_member || [];
  memberChart = new Chart(document.getElementById("member-chart"), {
    type: "bar",
    data: {
      labels: members.map((member) => member.member_name),
      datasets: [{
        label: "Số công việc",
        data: members.map((member) => member.task_count),
        backgroundColor: "#3b82f6",
        borderRadius: 6
      }]
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      scales: { x: { beginAtZero: true, ticks: { precision: 0 } } },
      plugins: { legend: { display: false } }
    }
  });
}

function renderDueSoon(tasks) {
  dueSoonList.innerHTML = tasks.map((task) => {
    const status = taskStatusLabels[task.status] || task.status;
    return (
      "<tr>" +
      "<td>" + escapeHtml(task.title) + "</td>" +
      "<td>" + escapeHtml(formatDate(task.due_date)) + "</td>" +
      "<td>" + escapeHtml(status) + "</td>" +
      "<td>" + escapeHtml(task.assignee_name || "Chưa phân công") + "</td>" +
      "</tr>"
    );
  }).join("");
  dueSoonEmpty.hidden = tasks.length > 0;
  dueSoonList.closest(".dashboard-table-wrap").hidden = tasks.length === 0;
}

function renderDashboard(data) {
  const statusCounts = data.tasks_by_status || {};
  document.getElementById("stat-total").textContent = data.total_tasks || 0;
  document.getElementById("stat-todo").textContent = statusCounts.todo || 0;
  document.getElementById("stat-in-progress").textContent = statusCounts.in_progress || 0;
  document.getElementById("stat-done").textContent = statusCounts.done || 0;
  document.getElementById("stat-due-soon").textContent = data.due_soon_count || 0;
  document.getElementById("stat-unassigned").textContent =
    (data.unassigned_task_count || 0) + " Task chưa phân công";
  renderDueSoon(data.due_soon || []);
  renderCharts(data);
  dashboardContent.hidden = false;
  showDashboardMessage("");
}

async function loadDashboard(projectId) {
  const requestId = ++dashboardRequestId;
  dashboardContent.hidden = true;
  showDashboardMessage("Đang tải thống kê Dashboard...");
  dashboardRefresh.disabled = true;

  try {
    const response = await api.get(
      "/projects/" + encodeURIComponent(projectId) + "/tasks/statistics"
    );
    if (requestId !== dashboardRequestId) return;
    if (!response || !response.data || !response.data.tasks_by_status) {
      throw new Error("Dữ liệu thống kê trả về không hợp lệ.");
    }
    renderDashboard(response.data);
  } catch (error) {
    if (requestId !== dashboardRequestId) return;
    showDashboardMessage("Không thể tải Dashboard: " + error.message, "error");
  } finally {
    if (requestId === dashboardRequestId) dashboardRefresh.disabled = false;
  }
}

async function loadDashboardProjects() {
  if (!auth.getToken()) {
    dashboardProject.disabled = true;
    dashboardRefresh.disabled = true;
    dashboardProject.innerHTML = '<option value="">Đăng nhập để chọn dự án</option>';
    showDashboardMessage("");
    dashboardLoginPrompt.hidden = false;
    return;
  }

  try {
    const response = await api.get("/projects", {
      member_only: true,
      page: 1,
      page_size: 100,
      sort_by: "name",
      sort_order: "asc"
    });
    const projects = response && response.data && response.data.items;
    if (!Array.isArray(projects)) {
      throw new Error("Danh sách dự án trả về không hợp lệ.");
    }

    dashboardProject.innerHTML = projects.map((project) =>
      '<option value="' + Number(project.id) + '">' + escapeHtml(project.name) + "</option>"
    ).join("");

    if (!projects.length) {
      dashboardProject.disabled = true;
      dashboardRefresh.disabled = true;
      dashboardProject.innerHTML = '<option value="">Chưa tham gia dự án nào</option>';
      showDashboardMessage("Bạn chưa tham gia dự án nào. Tham gia một dự án để xem thống kê.");
      return;
    }

    const requestedProjectId = new URLSearchParams(window.location.search).get("project_id");
    const hasRequestedProject = projects.some(
      (project) => String(project.id) === requestedProjectId
    );
    dashboardProject.value = hasRequestedProject
      ? requestedProjectId
      : String(projects[0].id);
    dashboardProject.disabled = false;
    dashboardRefresh.disabled = false;
    dashboardLoginPrompt.hidden = true;
    await loadDashboard(dashboardProject.value);
  } catch (error) {
    if (error.status === 404) {
      dashboardProject.disabled = true;
      dashboardRefresh.disabled = true;
      dashboardProject.innerHTML = '<option value="">Chưa tham gia dự án nào</option>';
      showDashboardMessage("Bạn chưa tham gia dự án nào. Tham gia một dự án để xem thống kê.");
      return;
    }
    dashboardProject.disabled = true;
    dashboardRefresh.disabled = true;
    showDashboardMessage("Không thể tải danh sách dự án: " + error.message, "error");
  }
}

document.getElementById("api-url").textContent = CONFIG.API_BASE_URL;
document.getElementById("btn-recheck").addEventListener("click", checkHealth);
dashboardProject.addEventListener("change", () => loadDashboard(dashboardProject.value));
dashboardRefresh.addEventListener("click", () => {
  if (dashboardProject.value) loadDashboard(dashboardProject.value);
});

checkHealth();
loadDashboardProjects();
