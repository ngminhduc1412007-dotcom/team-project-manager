// Các hàm tiện ích dùng chung
function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function formatDate(value) {
  if (!value) return "—";
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value.trim())) {
    const parts = value.trim().split("-").map(Number);
    const localDate = new Date(parts[0], parts[1] - 1, parts[2]);
    if (!isNaN(localDate.getTime())) return localDate.toLocaleDateString("vi-VN");
  }
  const d = new Date(value);
  if (isNaN(d.getTime())) return value;
  return d.toLocaleDateString("vi-VN");
}

function resolveAvatarUrl(url) {
  if (!url || typeof url !== "string") return "";
  const cleaned = url.trim();
  if (!cleaned) return "";
  if (/^https?:\/\//i.test(cleaned) || cleaned.startsWith("blob:")) {
    return cleaned;
  }
  if (cleaned.startsWith("/uploads/")) {
    try {
      const apiOrigin =
        typeof CONFIG !== "undefined" && CONFIG.API_BASE_URL
          ? new URL(CONFIG.API_BASE_URL, window.location.origin).origin
          : window.location.origin;
      return apiOrigin + cleaned;
    } catch {
      return cleaned;
    }
  }
  return "";
}

function showToast(message, type = "success") {
  let container = document.getElementById("sph-toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "sph-toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }
  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => {
    toast.remove();
    if (container && container.childElementCount === 0) {
      container.remove();
    }
  }, 3200);
}

// Quản lý xác thực, token và phiên làm việc
const auth = {
  // 1. Lưu & lấy token từ localStorage
  getToken: function () {
    return localStorage.getItem("token");
  },
  setToken: function (token) {
    if (token) {
      localStorage.setItem("token", token);
    } else {
      localStorage.removeItem("token");
    }
  },
  getRefreshToken: function () {
    return localStorage.getItem("refresh_token");
  },
  setRefreshToken: function (token) {
    if (token) {
      localStorage.setItem("refresh_token", token);
    } else {
      localStorage.removeItem("refresh_token");
    }
  },

  // 2. Lưu & lấy thông tin người dùng từ localStorage
  getUser: function () {
    try {
      const user = localStorage.getItem("user");
      return user ? JSON.parse(user) : null;
    } catch {
      return null;
    }
  },
  setUser: function (user) {
    if (user) {
      localStorage.setItem("user", JSON.stringify(user));
    } else {
      localStorage.removeItem("user");
    }
  },

  // 3. Kiểm tra xem đã đăng nhập hay chưa
  isAuthenticated: function () {
    return Boolean(localStorage.getItem("token"));
  },

  // Xóa toàn bộ dữ liệu phiên cục bộ để tránh rò rỉ giữa các tài khoản
  clearSessionStorage: function () {
    localStorage.removeItem("token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user");
    try {
      const keysToRemove = [];
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith("sph_")) {
          keysToRemove.push(key);
        }
      }
      keysToRemove.forEach((k) => localStorage.removeItem(k));
      sessionStorage.removeItem("sph_active_project_id");
    } catch {
      // Bỏ qua nếu storage không khả dụng
    }
  },

  // 4. Đăng xuất: xóa toàn bộ dữ liệu phiên và chuyển về trang đăng nhập
  logout: function (reasonQuery = "logout=true") {
    this.clearSessionStorage();
    const root = document.body.dataset.root || "./";
    window.location.href = root + "pages/login.html?" + reasonQuery;
  },

  // 5. Auth Guard: Tự chuyển về trang đăng nhập khi chưa đăng nhập
  requireAuth: function () {
    if (!this.isAuthenticated()) {
      const root = document.body.dataset.root || "./";
      const current = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.replace(root + "pages/login.html?redirect=" + current + "&reason=auth_required");
      return false;
    }
    return true;
  },

  // 6. Guest Guard: Nếu đã đăng nhập thì tự chuyển sang trang dự án
  redirectIfAuth: function () {
    if (this.isAuthenticated()) {
      const root = document.body.dataset.root || "./";
      window.location.replace(root + "pages/projects.html");
      return true;
    }
    return false;
  }
};
