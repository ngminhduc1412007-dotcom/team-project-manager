// ==========================================================
// TRANG DANH SÁCH DỰ ÁN (PROJECTS.JS)
// Hỗ trợ tìm kiếm theo tên, phân trang, sắp xếp và lọc dự án
// ==========================================================

// 1. Trạng thái truy vấn (Query State) theo đúng đặc tả yêu cầu
const queryState = {
  search: "",              // name / search: Tìm kiếm theo tên dự án (chứa chuỗi, không phân biệt hoa thường)
  page: 1,                 // page: Trang hiện tại (>= 1, mặc định 1)
  page_size: 10,           // page_size: Số bản ghi mỗi trang (1-100, mặc định 10)
  sort_by: "created_at",   // sort_by: Trường sắp xếp (id, name, created_at, updated_at, deadline; mặc định created_at)
  sort_order: "desc",      // sort_order: Thứ tự sắp xếp (asc hoặc desc; mặc định desc)
  owner_id: null,          // owner_id: Lọc theo ID chủ dự án
  my: false,               // my=true: Chỉ lấy dự án của người đang đăng nhập
  status: "ALL"            // Lọc trạng thái (ALL, ACTIVE, PLANNING, COMPLETED)
};

// 3. Các phần tử DOM
const grid = document.getElementById("project-grid");
const emptyState = document.getElementById("empty-state");
const emptyTitle = document.getElementById("empty-title");
const emptyDesc = document.getElementById("empty-desc");
const searchInput = document.getElementById("search-input");
const filterGroup = document.getElementById("filter-group");
const myFilterGroup = document.getElementById("my-filter-group");
const sortBySelect = document.getElementById("sort-by");
const sortOrderSelect = document.getElementById("sort-order");
const pageSizeSelect = document.getElementById("page-size");
const paginationWrapper = document.getElementById("pagination-wrapper");
const paginationInfo = document.getElementById("pagination-info");
const paginationControls = document.getElementById("pagination-controls");

// Modal DOM
const modal = document.getElementById("create-modal");
const btnOpenModal = document.getElementById("btn-open-modal");
const btnEmptyCreate = document.getElementById("btn-empty-create");
const btnCloseModal = document.getElementById("btn-close-modal");
const btnCancelModal = document.getElementById("btn-cancel-modal");
const createForm = document.getElementById("create-project-form");
const nameInput = document.getElementById("project-name");
const descInput = document.getElementById("project-desc");
const startDateInput = document.getElementById("start-date");
const endDateInput = document.getElementById("end-date");
const statusInput = document.getElementById("project-status");
const nameError = document.getElementById("name-error");

// Delete Mode DOM Elements
const btnToggleDeleteMode = document.getElementById("btn-toggle-delete-mode");
const batchDeleteBar = document.getElementById("batch-delete-bar");
const checkboxSelectAll = document.getElementById("checkbox-select-all");
const selectedCountText = document.getElementById("selected-count-text");
const deleteSelectedBadge = document.getElementById("delete-selected-badge");
const btnCancelDeleteMode = document.getElementById("btn-cancel-delete-mode");
const btnConfirmDeleteSelected = document.getElementById("btn-confirm-delete-selected");

// Delete Modal DOM Elements
const deleteModal = document.getElementById("delete-modal");
const btnCloseDeleteModal = document.getElementById("btn-close-delete-modal");
const btnCancelDeleteModal = document.getElementById("btn-cancel-delete-modal");
const btnExecuteDelete = document.getElementById("btn-execute-delete");
const deleteModalQuestion = document.getElementById("delete-modal-question");
const deleteModalProjectList = document.getElementById("delete-modal-project-list");

// State for Delete Mode
let isDeleteMode = false;
const selectedProjectIds = new Set();
let currentLoadedProjects = [];

// Helper: Hiển thị badge trạng thái
function getBadge(status) {
  const s = String(status || "").toLowerCase();
  if (s === "active" || s === "in_progress") return '<span class="badge badge-active">Đang làm</span>';
  if (s === "planning") return '<span class="badge badge-planning">Lên kế hoạch</span>';
  return '<span class="badge badge-completed">Đã hoàn thành</span>';
}

function getEffectiveProjectStatus(p) {
  if (p && p.status) {
    const raw = String(p.status).toUpperCase();
    if (raw === "IN_PROGRESS") return "ACTIVE";
    return raw;
  }
  const saved = localStorage.getItem("sph_project_status_" + p.id);
  if (saved) return saved;
  return "ACTIVE";
}

function getEffectiveMemberCount(p) {
  return getProjectMembersList(p).length || p.members || 1;
}

const MEMBER_AVATAR_COLORS = ["#163b65", "#2563eb", "#0891b2", "#059669", "#7c3aed", "#d97706"];

function getMemberInitials(name) {
  const parts = String(name || "SV").trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "SV";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function getMemberAvatarColor(key) {
  const str = String(key || "0");
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = (hash * 31 + str.charCodeAt(i)) >>> 0;
  }
  return MEMBER_AVATAR_COLORS[hash % MEMBER_AVATAR_COLORS.length];
}

function getProjectMembersList(p) {
  if (!p) return [];
  if (Array.isArray(p.members) && p.members.length > 0) {
    return p.members.map((m) => ({
      id: m.user_id || (m.user && m.user.id) || m.id,
      full_name: (m.user && (m.user.full_name || m.user.email)) || m.full_name || m.email || "Thành viên",
      email: (m.user && m.user.email) || m.email || "",
      role: String(m.role || "member").toLowerCase(),
    }));
  }

  const ownerName = (p.owner && (p.owner.full_name || p.owner.email)) || "Chủ dự án";
  return [{
    id: p.owner_id || (p.owner && p.owner.id) || 1,
    full_name: ownerName,
    email: (p.owner && p.owner.email) || "",
    role: "owner",
  }];
}

function renderProjectMembersStrip(p) {
  const list = getProjectMembersList(p);
  const roleLabel = { owner: "Chủ dự án", admin: "Quản trị", member: "Thành viên", viewer: "Chỉ xem" };
  const maxVisible = 3;
  const visible = list.slice(0, maxVisible);
  const remain = list.length - visible.length;

  const avatarsHtml = list.slice(0, 4).map((m) => {
    const bg = getMemberAvatarColor(m.full_name + m.id);
    const title = escapeHtml(m.full_name) + " (" + (roleLabel[m.role] || "Thành viên") + ")";
    return '<span class="project-member-avatar" style="background:' + bg + ';" title="' + title + '">' +
      escapeHtml(getMemberInitials(m.full_name)) +
      '</span>';
  }).join("");

  const namesHtml = visible.map((m) => {
    const isOwnerRole = m.role === "owner";
    return '<span class="project-member-pill' + (isOwnerRole ? " is-owner" : "") + '" title="' +
      escapeHtml(m.full_name) + " (" + (roleLabel[m.role] || "Thành viên") + ")" + '">' +
      escapeHtml(m.full_name) +
      '</span>';
  }).join("") + (remain > 0 ? '<span class="project-member-more">+' + remain + ' khác</span>' : "");

  return (
    '<div class="project-members-box">' +
    '<div class="project-members-head">' +
    '<span>Thành viên đang làm (' + list.length + ')</span>' +
    '<a href="members.html?project_id=' + p.id + '" class="project-members-manage">Quản lý &rarr;</a>' +
    '</div>' +
    '<div class="project-members-row">' +
    '<div class="project-avatar-stack">' + avatarsHtml + '</div>' +
    '<div class="project-member-names">' + namesHtml + '</div>' +
    '</div>' +
    '</div>'
  );
}

function canUserChangeProjectStatus(p) {
  const currentUser = (typeof auth !== "undefined" && auth.getUser) ? auth.getUser() : null;
  if (!currentUser) return false;
  const sysRole = String(currentUser.role || currentUser.system_role || "").toLowerCase();
  if (sysRole === "admin") return true;
  if (Number(p.owner_id) === Number(currentUser.id)) return true;
  return false;
}

async function handleQuickStatusChange(projectId, newStatus) {
  const target = currentLoadedProjects.find((item) => Number(item.id) === Number(projectId));
  if (target && !canUserChangeProjectStatus(target)) {
    showToast("Chỉ Chủ dự án hoặc Admin hệ thống mới có quyền đổi trạng thái dự án.", "error");
    loadProjects();
    return;
  }

  const backendStatusMap = {
    PLANNING: "planning",
    ACTIVE: "in_progress",
    COMPLETED: "completed"
  };

  try {
    if (typeof api !== "undefined" && api.patch) {
      await api.patch("/projects/" + projectId + "/status", {
        status: backendStatusMap[newStatus] || "in_progress"
      });
    }
  } catch (e) {
    showToast((e && e.message) || "Không thể đổi trạng thái dự án.", "error");
    loadProjects();
    return;
  }

  if (target) target.status = backendStatusMap[newStatus] || newStatus;

  const labelMap = {
    PLANNING: "Lên kế hoạch",
    ACTIVE: "Đang làm",
    COMPLETED: "Đã hoàn thành"
  };
  showToast("Đã đổi trạng thái dự án sang: " + (labelMap[newStatus] || newStatus), "success");
  loadProjects();
}

// 4. Tải danh sách dự án từ API backend
async function loadProjects() {
  let statusParam = undefined;
  if (queryState.status && queryState.status !== "ALL") {
    statusParam = queryState.status.toLowerCase();
    if (statusParam === "active") statusParam = "in_progress";
  }

  const params = {
    search: queryState.search || undefined,
    name: queryState.search || undefined,
    page: queryState.page,
    page_size: queryState.page_size,
    sort_by: queryState.sort_by,
    sort_order: queryState.sort_order,
    my: queryState.my ? true : undefined,
    owner_id: queryState.owner_id || undefined,
    status: statusParam,
  };

  try {
    const res = await api.get("/projects", params);
    if (res && res.data && Array.isArray(res.data.items) && res.data.meta) {
      renderProjectList(res.data.items);
      renderPagination(res.data.meta);
      return;
    }
    renderProjectList([]);
  } catch (err) {
    // Nếu backend trả về 404: Nếu đang ở trang > 1 (ví dụ vừa xóa mục cuối của trang 2), lùi về trang trước
    if (err && err.status === 404) {
      if (queryState.page > 1) {
        queryState.page -= 1;
        return loadProjects();
      }
      renderProjectList([]);
      return;
    }
    // Nếu backend trả về 401: yêu cầu đăng nhập lại
    if (err && err.status === 401) {
      grid.innerHTML = "";
      emptyState.style.display = "block";
      paginationWrapper.style.display = "none";
      emptyTitle.textContent = "Phiên đăng nhập đã hết hạn";
      emptyDesc.innerHTML = 'Vui lòng <a href="login.html" style="color: var(--color-primary); font-weight: bold; text-decoration: underline;">đăng nhập lại</a> để xem danh sách dự án của bạn.';
      return;
    }

    grid.innerHTML = "";
    emptyState.style.display = "block";
    paginationWrapper.style.display = "none";
    emptyTitle.textContent = "Không thể tải danh sách dự án";
    emptyDesc.textContent = (err && err.message) || "Không thể kết nối đến máy chủ Backend.";
  }
}

// 6. Render danh sách thẻ dự án
function renderProjectList(items) {
  currentLoadedProjects = items || [];

  if (!items || items.length === 0) {
    grid.innerHTML = "";
    emptyState.style.display = "block";
    paginationWrapper.style.display = "none";

    if (queryState.search) {
      emptyTitle.textContent = 'Không tìm thấy dự án phù hợp với "' + queryState.search + '"';
      emptyDesc.textContent = "Vui lòng thử tìm với từ khóa khác hoặc bấm nút Tạo dự án mới.";
    } else if (queryState.my) {
      emptyTitle.textContent = "Bạn chưa có dự án nào";
      emptyDesc.textContent = "Bấm nút 'Tất cả dự án' để xem các dự án khác hoặc bấm Tạo dự án mới bên dưới.";
    } else {
      emptyTitle.textContent = "Chưa có dự án nào";
      emptyDesc.textContent = "Hiện chưa có dự án nào trong danh mục này.";
    }
    return;
  }

  emptyState.style.display = "none";
  paginationWrapper.style.display = "flex";

  grid.innerHTML = items.map((p) => {
    const effectiveStatus = getEffectiveProjectStatus(p);
    const memberCount = getEffectiveMemberCount(p);
    const canEditStatus = canUserChangeProjectStatus(p);
    const percent = p.total_tasks > 0 ? Math.round((p.done_tasks / p.total_tasks) * 100) : 0;
    const deadlineText = p.deadline || p.end_date ? formatDate(p.deadline || p.end_date) : "Chưa đặt";
    const createdText = p.created_at ? formatDate(p.created_at) : "—";
    const ownerName = (p.owner && (p.owner.full_name || p.owner.email)) ? p.owner.full_name || p.owner.email : "Sinh viên PTIT";

    const isSelected = selectedProjectIds.has(p.id);
    const cardStyle = isDeleteMode
      ? ("position: relative; cursor: pointer; transition: all 0.2s;" + (isSelected ? " border: 2px solid #ef4444; background: #fff5f5; box-shadow: 0 4px 14px rgba(239, 68, 68, 0.15); transform: translateY(-2px);" : " border: 1px dashed #cbd5e1;"))
      : "position: relative;";

    const checkboxHtml = isDeleteMode
      ? '<div class="card-select-checkbox-wrap" style="position: absolute; top: 12px; left: 12px; z-index: 5;">' +
      '<input type="checkbox" class="project-card-checkbox" data-id="' + p.id + '" ' + (isSelected ? "checked" : "") + ' style="width: 20px; height: 20px; cursor: pointer; accent-color: #ef4444;">' +
      '</div>'
      : '';

    const headerPaddingStyle = isDeleteMode ? 'padding-left: 28px;' : '';

    const deleteCardBtn = canEditStatus
        ? '<button type="button" class="btn btn-small btn-card-delete" ' +
        'data-delete-id="' + p.id + '" data-delete-name="' + escapeHtml(p.name) + '" ' +
        'style="background: #fee2e2; color: #b91c1c; border: 1.5px solid #f87171; font-weight: 700; padding: 6px 14px; display: inline-flex; align-items: center; gap: 4px; border-radius: 6px; cursor: pointer; transition: all 0.2s;" ' +
        'onmouseover="this.style.background=\'#dc2626\'; this.style.color=\'#ffffff\'; this.style.borderColor=\'#b91c1c\'; this.style.boxShadow=\'0 2px 8px rgba(220, 38, 38, 0.35)\';" ' +
        'onmouseout="this.style.background=\'#fee2e2\'; this.style.color=\'#b91c1c\'; this.style.borderColor=\'#f87171\'; this.style.boxShadow=\'none\';" ' +
        'title="Xóa dự án này">' +
        '🗑️ Xóa' +
        '</button>'
        : '';

    const membersStripHtml = renderProjectMembersStrip(p);

    return (
      '<article class="project-card" data-id="' + p.id + '" style="' + cardStyle + '">' +
      checkboxHtml +
      '<div class="project-card-header" style="' + headerPaddingStyle + '">' +
      '<h3 class="project-title">' + escapeHtml(p.name) + '</h3>' +
      getBadge(effectiveStatus) +
      '</div>' +
      '<p class="project-desc">' + escapeHtml(p.description || "Chưa có mô tả.") + '</p>' +
      '<div class="project-meta">' +
      '<span>🎯 Deadline: <strong>' + deadlineText + '</strong></span>' +
      '<span>👥 ' + memberCount + ' thành viên</span>' +
      '</div>' +
      '<div class="project-meta" style="font-size: 11px; color: var(--color-muted); margin-bottom: 8px;">' +
      '<span>👤 Chủ sở hữu: ' + escapeHtml(ownerName) + '</span>' +
      '<span>📅 Tạo: ' + createdText + '</span>' +
      '</div>' +
      membersStripHtml +
      '<div style="display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 10px; font-size: 12px;">' +
      '<span style="color: var(--color-muted);">Đổi trạng thái (Owner/Admin):</span>' +
      '<select onchange="handleQuickStatusChange(' + p.id + ', this.value)" style="width: 145px; padding: 4px 8px; font-size: 12px;" ' + (canEditStatus ? "" : "disabled") + '>' +
      '<option value="PLANNING"' + (effectiveStatus === "PLANNING" ? " selected" : "") + '>Lên kế hoạch</option>' +
      '<option value="ACTIVE"' + (effectiveStatus === "ACTIVE" ? " selected" : "") + '>Đang làm</option>' +
      '<option value="COMPLETED"' + (effectiveStatus === "COMPLETED" ? " selected" : "") + '>Đã hoàn thành</option>' +
      '</select>' +
      '</div>' +
      '<div class="progress-wrap">' +
      '<div class="progress-info">' +
      '<span>Tiến độ hoàn thành</span>' +
      '<strong>' + percent + '% (' + (p.done_tasks || 0) + '/' + (p.total_tasks || 0) + ' việc)</strong>' +
      '</div>' +
      '<div class="progress-track">' +
      '<div class="progress-fill" style="width: ' + percent + '%;"></div>' +
      '</div>' +
      '</div>' +
      '<div class="project-card-actions">' +
      '<a href="tasks.html?project_id=' + p.id + '" class="btn btn-small btn-primary" style="flex: 1;">' +
      'Xem chi tiết' +
      '</a>' +
      '<a href="members.html?project_id=' + p.id + '" class="btn btn-small">' +
      'Thành viên' +
      '</a>' +
      deleteCardBtn +
      '</div>' +
      '</article>'
    );
  }).join("");
}

// 7. Render thanh phân trang
function renderPagination(meta) {
  if (!meta || meta.total_records === 0) {
    paginationWrapper.style.display = "none";
    return;
  }

  paginationWrapper.style.display = "flex";

  const startRecord = (meta.page - 1) * meta.page_size + 1;
  const endRecord = Math.min(meta.page * meta.page_size, meta.total_records);

  paginationInfo.innerHTML =
    'Hiển thị <strong>' + startRecord + ' - ' + endRecord + '</strong> trên tổng số <strong>' + meta.total_records + '</strong> dự án (Trang ' + meta.page + '/' + meta.total_pages + ')';

  let buttonsHtml = "";

  // Nút « Trước
  buttonsHtml +=
    '<button type="button" class="pagination-btn" data-page="' + (meta.page - 1) + '" ' +
    (!meta.has_prev ? 'disabled title="Đang ở trang đầu"' : 'title="Trang trước"') +
    '>« Trước</button>';

  // Các nút số trang
  for (let i = 1; i <= meta.total_pages; i++) {
    // Nếu tổng số trang > 7, hiển thị thông minh các trang gần trang hiện tại
    if (meta.total_pages > 7) {
      if (i === 1 || i === meta.total_pages || (i >= meta.page - 1 && i <= meta.page + 1)) {
        const activeClass = i === meta.page ? "active" : "";
        buttonsHtml += '<button type="button" class="pagination-btn ' + activeClass + '" data-page="' + i + '">' + i + '</button>';
      } else if (i === meta.page - 2 || i === meta.page + 2) {
        buttonsHtml += '<span class="pagination-ellipsis">…</span>';
      }
    } else {
      const activeClass = i === meta.page ? "active" : "";
      buttonsHtml += '<button type="button" class="pagination-btn ' + activeClass + '" data-page="' + i + '">' + i + '</button>';
    }
  }

  // Nút Tiếp »
  buttonsHtml +=
    '<button type="button" class="pagination-btn" data-page="' + (meta.page + 1) + '" ' +
    (!meta.has_next ? 'disabled title="Đang ở trang cuối"' : 'title="Trang tiếp"') +
    '>Tiếp »</button>';

  paginationControls.innerHTML = buttonsHtml;
}

// 8. Chuyển trang
function goToPage(targetPage) {
  queryState.page = Number(targetPage);
  loadProjects();

  // Cuộn nhẹ lên đầu lưới dự án
  if (grid) {
    grid.scrollIntoView({ behavior: "smooth", block: "start" });
  }
}

// 9. Lắng nghe sự kiện tương tác

// 9.1. Tìm kiếm theo tên (name / search)
let searchDebounceTimer = null;
if (searchInput) {
  searchInput.addEventListener("input", (e) => {
    clearTimeout(searchDebounceTimer);
    searchDebounceTimer = setTimeout(() => {
      queryState.search = e.target.value.trim();
      queryState.page = 1; // Tìm kiếm tự động về trang 1
      loadProjects();
    }, 250);
  });
}

// 9.2. Lọc Dự án của tôi (my=true)
if (myFilterGroup) {
  myFilterGroup.addEventListener("click", (e) => {
    const btn = e.target.closest(".filter-btn");
    if (!btn) return;
    myFilterGroup.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");

    queryState.my = btn.dataset.my === "true";
    queryState.page = 1;
    loadProjects();
  });
}

// 9.3. Lọc theo trạng thái
if (filterGroup) {
  filterGroup.addEventListener("click", (e) => {
    const btn = e.target.closest(".filter-btn");
    if (!btn) return;
    filterGroup.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");

    queryState.status = btn.dataset.status;
    queryState.page = 1;
    loadProjects();
  });
}

// 9.4. Sắp xếp trường (sort_by)
if (sortBySelect) {
  sortBySelect.addEventListener("change", (e) => {
    queryState.sort_by = e.target.value;
    queryState.page = 1;
    loadProjects();
  });
}

// 9.5. Sắp xếp thứ tự (sort_order)
if (sortOrderSelect) {
  sortOrderSelect.addEventListener("change", (e) => {
    queryState.sort_order = e.target.value;
    queryState.page = 1;
    loadProjects();
  });
}

// 9.6. Kích thước trang (page_size)
if (pageSizeSelect) {
  pageSizeSelect.addEventListener("change", (e) => {
    queryState.page_size = Number(e.target.value);
    queryState.page = 1;
    loadProjects();
  });
}

// 9.7. Click các nút trên thanh phân trang (Pagination Controls)
if (paginationControls) {
  paginationControls.addEventListener("click", (e) => {
    const btn = e.target.closest(".pagination-btn");
    if (!btn || btn.disabled) return;
    const targetPage = Number(btn.dataset.page);
    if (targetPage && targetPage !== queryState.page) {
      goToPage(targetPage);
    }
  });
}

// 10. Quản lý Popup Modal Tạo dự án mới
function openModal() {
  modal.classList.add("is-open");
  nameInput.value = "";
  descInput.value = "";
  nameInput.classList.remove("is-invalid");
  nameError.classList.remove("is-visible");
  nameInput.focus();
}

function closeModal() {
  modal.classList.remove("is-open");
  createForm.reset();
  nameInput.classList.remove("is-invalid");
  nameError.classList.remove("is-visible");
}

if (btnOpenModal) btnOpenModal.addEventListener("click", openModal);
if (btnEmptyCreate) btnEmptyCreate.addEventListener("click", openModal);
if (btnCloseModal) btnCloseModal.addEventListener("click", closeModal);
if (btnCancelModal) btnCancelModal.addEventListener("click", closeModal);

modal.addEventListener("click", (e) => {
  if (e.target === modal) closeModal();
});

nameInput.addEventListener("input", () => {
  nameInput.classList.remove("is-invalid");
  nameError.classList.remove("is-visible");
});

// 11. Gửi form tạo dự án mới
createForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = nameInput.value.trim();
  const desc = descInput.value.trim();
  const startDate = startDateInput.value || null;
  const deadline = endDateInput.value || null;
  let statusVal = statusInput.value.toLowerCase();
  if (statusVal === "active") statusVal = "in_progress";

  if (!name) {
    nameInput.classList.add("is-invalid");
    nameError.textContent = "Vui lòng nhập tên đề tài / dự án";
    nameError.classList.add("is-visible");
    nameInput.focus();
    return;
  }

  if (startDate && deadline && deadline < startDate) {
    showToast("Hạn chót (deadline) không được nhỏ hơn ngày bắt đầu!", "error");
    if (endDateInput) endDateInput.focus();
    return;
  }

  const token = typeof auth !== "undefined" && auth.getToken ? auth.getToken() : null;
  if (!token) {
    showToast("Vui lòng đăng nhập trước khi tạo dự án mới!", "error");
    setTimeout(() => {
      window.location.href = "login.html";
    }, 1200);
    return;
  }

  const btnSubmit = document.getElementById("btn-submit-project");
  if (btnSubmit) {
    btnSubmit.disabled = true;
    btnSubmit.textContent = "Đang tạo dự án...";
  }

  try {
    const payload = {
      name: name,
      description: desc || null,
      start_date: startDate ? `${startDate}T00:00:00` : null,
      deadline: deadline ? `${deadline}T23:59:59` : null,
      status: statusVal,
    };

    await api.post("/projects", payload);

    closeModal();
    showToast("Tạo dự án mới thành công!", "success");

    // Về trang 1 và tải lại danh sách dự án
    queryState.page = 1;
    await loadProjects();
  } catch (err) {
    showToast(err.message || "Tạo dự án thất bại", "error");
  } finally {
    if (btnSubmit) {
      btnSubmit.disabled = false;
      btnSubmit.textContent = "Tạo dự án";
    }
  }
});

// 12. Chế độ chọn và xóa nhiều dự án (Batch Delete Mode)
function toggleDeleteMode(enable) {
  isDeleteMode = typeof enable === "boolean" ? enable : !isDeleteMode;
  if (!isDeleteMode) {
    selectedProjectIds.clear();
  }
  updateDeleteModeUI();
  renderProjectList(currentLoadedProjects);
}

function updateDeleteModeUI() {
  if (isDeleteMode) {
    if (btnToggleDeleteMode) {
      btnToggleDeleteMode.innerHTML = '<span style="font-size: 16px;">✖️</span><span>Hủy chọn xóa</span>';
      btnToggleDeleteMode.className = "btn";
      btnToggleDeleteMode.style.background = "#dc2626";
      btnToggleDeleteMode.style.color = "#ffffff";
      btnToggleDeleteMode.style.border = "1.5px solid #b91c1c";
      btnToggleDeleteMode.style.boxShadow = "0 0 0 3px rgba(239, 68, 68, 0.35)";
    }
    if (batchDeleteBar) batchDeleteBar.style.display = "flex";
  } else {
    if (btnToggleDeleteMode) {
      btnToggleDeleteMode.innerHTML = '<span style="font-size: 16px;">🗑️</span><span>Xóa dự án</span>';
      btnToggleDeleteMode.className = "btn";
      btnToggleDeleteMode.style.background = "#fee2e2";
      btnToggleDeleteMode.style.color = "#b91c1c";
      btnToggleDeleteMode.style.border = "1.5px solid #ef4444";
      btnToggleDeleteMode.style.boxShadow = "0 2px 6px rgba(239, 68, 68, 0.25)";
    }
    if (batchDeleteBar) batchDeleteBar.style.display = "none";
  }

  const count = selectedProjectIds.size;
  if (selectedCountText) selectedCountText.textContent = count;
  if (deleteSelectedBadge) deleteSelectedBadge.textContent = count;
  if (btnConfirmDeleteSelected) btnConfirmDeleteSelected.disabled = count === 0;

  if (checkboxSelectAll) {
    if (currentLoadedProjects.length > 0 && currentLoadedProjects.every(p => selectedProjectIds.has(p.id))) {
      checkboxSelectAll.checked = true;
      checkboxSelectAll.indeterminate = false;
    } else if (count > 0 && currentLoadedProjects.some(p => selectedProjectIds.has(p.id))) {
      checkboxSelectAll.checked = false;
      checkboxSelectAll.indeterminate = true;
    } else {
      checkboxSelectAll.checked = false;
      checkboxSelectAll.indeterminate = false;
    }
  }
}

function openSingleDeleteModal(id, name) {
  selectedProjectIds.clear();
  selectedProjectIds.add(id);
  if (deleteModalQuestion) {
    deleteModalQuestion.textContent = 'Bạn có chắc chắn muốn xóa dự án "' + name + '" không?';
  }
  if (deleteModalProjectList) {
    deleteModalProjectList.innerHTML = '<div style="padding: 6px 0; font-weight: 600; color: #ef4444;">• ' + escapeHtml(name) + '</div>';
  }
  if (deleteModal) deleteModal.classList.add("is-open");
}
window.openSingleDeleteModal = openSingleDeleteModal;

function openBatchDeleteModal() {
  if (selectedProjectIds.size === 0) {
    showToast("Vui lòng chọn ít nhất một dự án cần xóa!", "warning");
    return;
  }
  const selectedList = [];
  for (const id of selectedProjectIds) {
    const p = currentLoadedProjects.find(item => item.id === id);
    if (p) selectedList.push(p);
  }
  if (deleteModalQuestion) {
    deleteModalQuestion.textContent = 'Bạn có chắc chắn muốn xóa ' + selectedList.length + ' dự án đã chọn không?';
  }
  if (deleteModalProjectList) {
    deleteModalProjectList.innerHTML = selectedList
      .map(p => '<div style="padding: 4px 0; border-bottom: 1px solid #e2e8f0; font-weight: 500;">• ' + escapeHtml(p.name) + '</div>')
      .join("");
  }
  if (deleteModal) deleteModal.classList.add("is-open");
}

function closeDeleteModal() {
  if (deleteModal) deleteModal.classList.remove("is-open");
}

async function executeDeleteProjects() {
  if (selectedProjectIds.size === 0) return;

  if (btnExecuteDelete) {
    btnExecuteDelete.disabled = true;
    btnExecuteDelete.textContent = "Đang xóa...";
  }

  let successCount = 0;
  let errorCount = 0;
  const idsToDelete = Array.from(selectedProjectIds);

  for (const id of idsToDelete) {
    try {
      await api.delete('/projects/' + id);
      selectedProjectIds.delete(id);
      successCount++;
    } catch (err) {
      console.warn('Lỗi khi gọi API xóa dự án #' + id + ':', err);
      errorCount++;
    }
  }

  if (btnExecuteDelete) {
    btnExecuteDelete.disabled = false;
    btnExecuteDelete.textContent = "Xác nhận xóa";
  }

  closeDeleteModal();

  if (successCount > 0) {
    showToast('Đã xóa thành công ' + successCount + ' dự án!', "success");
  }
  if (errorCount > 0) {
    showToast('Có ' + errorCount + ' dự án không thể xóa (vui lòng kiểm tra quyền sở hữu).', "error");
  }

  isDeleteMode = false;
  selectedProjectIds.clear();
  updateDeleteModeUI();
  await loadProjects();
}

// Event listeners cho tính năng chọn xóa dự án
if (btnToggleDeleteMode) {
  btnToggleDeleteMode.addEventListener("click", () => toggleDeleteMode());
}

if (btnCancelDeleteMode) {
  btnCancelDeleteMode.addEventListener("click", () => toggleDeleteMode(false));
}

if (checkboxSelectAll) {
  checkboxSelectAll.addEventListener("change", (e) => {
    if (e.target.checked) {
      currentLoadedProjects.forEach(p => selectedProjectIds.add(p.id));
    } else {
      currentLoadedProjects.forEach(p => selectedProjectIds.delete(p.id));
    }
    updateDeleteModeUI();
    renderProjectList(currentLoadedProjects);
  });
}

if (btnConfirmDeleteSelected) {
  btnConfirmDeleteSelected.addEventListener("click", openBatchDeleteModal);
}

if (btnCloseDeleteModal) {
  btnCloseDeleteModal.addEventListener("click", closeDeleteModal);
}

if (btnCancelDeleteModal) {
  btnCancelDeleteModal.addEventListener("click", closeDeleteModal);
}

if (deleteModal) {
  deleteModal.addEventListener("click", (e) => {
    if (e.target === deleteModal) closeDeleteModal();
  });
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    if (modal && modal.classList.contains("is-open")) {
      closeModal();
    }
    if (deleteModal && deleteModal.classList.contains("is-open")) {
      closeDeleteModal();
    }
  }
});

if (btnExecuteDelete) {
  btnExecuteDelete.addEventListener("click", executeDeleteProjects);
}

// Bắt sự kiện click chọn thẻ dự án, nút xóa hoặc checkbox trên thẻ
if (grid) {
  grid.addEventListener("click", (e) => {
    const delBtn = e.target.closest(".btn-card-delete");
    if (delBtn) {
      e.stopPropagation();
      const delId = Number(delBtn.dataset.deleteId);
      const delName = delBtn.dataset.deleteName || "";
      if (delId) openSingleDeleteModal(delId, delName);
      return;
    }

    if (
      e.target.closest("a") ||
      e.target.closest("select") ||
      e.target.closest("button") ||
      e.target.closest("input.project-card-checkbox")
    ) {
      return;
    }
    if (!isDeleteMode) return;

    const card = e.target.closest(".project-card");
    if (!card) return;
    const projectId = Number(card.dataset.id);
    if (!projectId) return;

    if (selectedProjectIds.has(projectId)) {
      selectedProjectIds.delete(projectId);
    } else {
      selectedProjectIds.add(projectId);
    }
    updateDeleteModeUI();
    renderProjectList(currentLoadedProjects);
  });

  grid.addEventListener("change", (e) => {
    if (e.target.classList.contains("project-card-checkbox")) {
      const projectId = Number(e.target.dataset.id);
      if (e.target.checked) {
        selectedProjectIds.add(projectId);
      } else {
        selectedProjectIds.delete(projectId);
      }
      updateDeleteModeUI();
      renderProjectList(currentLoadedProjects);
    }
  });
}

// 13. Bảo vệ trang & Khởi chạy tải dữ liệu ban đầu
if (typeof auth === "undefined" || !auth.requireAuth || auth.requireAuth()) {
  loadProjects();
}
