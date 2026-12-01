// Layout chung: tự động nạp header tối giản thẩm mỹ và footer thống nhất cho toàn bộ trang
const MENU = [
  { href: "index.html", label: "Trang chủ" },
  { href: "pages/projects.html", label: "Dự án của tôi" },
  { href: "pages/tasks.html", label: "Nhiệm vụ" },
  { href: "pages/login.html", label: "Đăng nhập" },
];

function getActiveProjectIdForNav() {
  try {
    const params = new URLSearchParams(window.location.search);
    const paramId = params.get("project_id") || params.get("id");
    if (paramId && /^\d+$/.test(paramId)) {
      sessionStorage.setItem("sph_active_project_id", paramId);
      return paramId;
    }
    const stored = sessionStorage.getItem("sph_active_project_id");
    if (stored && /^\d+$/.test(stored)) {
      return stored;
    }
  } catch (e) {
    // Bỏ qua nếu sessionStorage không khả dụng
  }
  return "";
}

function getUserInitials(name) {
  const parts = String(name || "SV").trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "SV";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function renderLayout() {
  const root = document.body.dataset.root || "./";
  const currentPath = window.location.pathname;
  const user = typeof auth !== "undefined" && auth.getUser ? auth.getUser() : null;
  const isLoggedIn = typeof auth !== "undefined" && auth.isAuthenticated ? auth.isAuthenticated() : false;
  const activeProjectId = getActiveProjectIdForNav();
  const appName = (typeof CONFIG !== "undefined" && CONFIG.APP_NAME) || "Student Project Management System";
  const safeEsc = typeof escapeHtml === "function" ? escapeHtml : (v) => String(v || "");

  const links = MENU.map(function (item) {
    // Khi đã đăng nhập: giữ Trang chủ, Dự án của tôi, Nhiệm vụ (ẩn Đăng nhập)
    if (isLoggedIn && item.href === "pages/login.html") {
      return "";
    }
    // Khi chưa đăng nhập: ẩn các mục nội bộ (Dự án của tôi, Nhiệm vụ) trên Header
    if (!isLoggedIn && (item.href === "pages/projects.html" || item.href === "pages/tasks.html")) {
      return "";
    }

    let targetHref = root + item.href;
    if (activeProjectId && item.href === "pages/tasks.html") {
      targetHref += "?project_id=" + encodeURIComponent(activeProjectId);
    }

    const isActive =
      currentPath.endsWith("/" + item.href) ||
      (item.href === "index.html" && (currentPath.endsWith("/") || currentPath.endsWith("index.html")));
    const activeClass = isActive ? " active" : "";

    return (
      '<a href="' +
      targetHref +
      '" class="nav-link' +
      activeClass +
      '">' +
      item.label +
      "</a>"
    );
  }).join("");

  let userSection = "";
  if (isLoggedIn) {
    const displayName = (user && (user.full_name || user.email)) || "Sinh viên";
    const initials = getUserInitials(displayName);
    const avatarSrc =
      user && user.avatar_url && typeof resolveAvatarUrl === "function"
        ? resolveAvatarUrl(user.avatar_url)
        : "";
    const avatarHtml = avatarSrc
      ? '<span class="user-avatar-chip"><img src="' +
        safeEsc(avatarSrc) +
        '" alt="' +
        safeEsc(displayName) +
        '" style="width:100%;height:100%;object-fit:cover;border-radius:50%;" onerror="this.remove();"></span>'
      : '<span class="user-avatar-chip">' + safeEsc(initials) + "</span>";
    const isProfilePage = currentPath.endsWith("/pages/profile.html");
    userSection =
      '<div class="user-nav">' +
      '<a href="' +
      root +
      'pages/profile.html" class="user-profile-link' +
      (isProfilePage ? " is-active" : "") +
      '" title="Hồ sơ cá nhân & Bảo mật">' +
      avatarHtml +
      '<span class="user-name-text">' +
      safeEsc(displayName) +
      "</span>" +
      "</a>" +
      '<button type="button" class="btn btn-small btn-logout" id="btn-logout" onclick="auth.logout()" title="Đăng xuất khỏi tài khoản">Đăng xuất</button>' +
      "</div>";
  }

  const header = document.getElementById("app-header");
  if (header) {
    header.innerHTML =
      '<div class="container header-inner">' +
      '<a href="' +
      root +
      'index.html" class="brand" title="' +
      safeEsc(appName) +
      '">' +
      '<img src="' +
      root +
      'assets/images/logo.png" alt="' +
      safeEsc(appName) +
      '" class="brand-logo">' +
      "</a>" +
      '<button type="button" class="nav-toggle" id="btn-mobile-nav" aria-label="Mở menu điều hướng" aria-expanded="false" aria-controls="main-nav">' +
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">' +
      '<line x1="4" y1="7" x2="20" y2="7"></line>' +
      '<line x1="4" y1="12" x2="20" y2="12"></line>' +
      '<line x1="4" y1="17" x2="20" y2="17"></line>' +
      "</svg>" +
      "</button>" +
      '<nav class="nav" id="main-nav" aria-label="Điều hướng chính">' +
      '<div class="nav-links-group">' +
      links +
      "</div>" +
      userSection +
      "</nav>" +
      "</div>";

    const toggleBtn = document.getElementById("btn-mobile-nav");
    const mainNav = document.getElementById("main-nav");
    if (toggleBtn && mainNav) {
      const closeMenu = function () {
        mainNav.classList.remove("is-open");
        toggleBtn.setAttribute("aria-expanded", "false");
      };

      toggleBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        const willOpen = !mainNav.classList.contains("is-open");
        mainNav.classList.toggle("is-open", willOpen);
        toggleBtn.setAttribute("aria-expanded", willOpen ? "true" : "false");
      });

      if (!window.__sphLayoutGlobalListenersBound) {
        window.__sphLayoutGlobalListenersBound = true;
        document.addEventListener("click", function (e) {
          const hdr = document.getElementById("app-header");
          const nav = document.getElementById("main-nav");
          const btn = document.getElementById("btn-mobile-nav");
          if (hdr && nav && btn && !hdr.contains(e.target)) {
            nav.classList.remove("is-open");
            btn.setAttribute("aria-expanded", "false");
          }
        });

        document.addEventListener("keydown", function (e) {
          if (e.key === "Escape") {
            const nav = document.getElementById("main-nav");
            const btn = document.getElementById("btn-mobile-nav");
            if (nav && btn) {
              nav.classList.remove("is-open");
              btn.setAttribute("aria-expanded", "false");
            }
          }
        });

        window.addEventListener("resize", function () {
          if (window.innerWidth > 900) {
            const nav = document.getElementById("main-nav");
            const btn = document.getElementById("btn-mobile-nav");
            if (nav && btn) {
              nav.classList.remove("is-open");
              btn.setAttribute("aria-expanded", "false");
            }
          }
        });
      }
    }
  }

  const footer = document.getElementById("app-footer");
  if (footer) {
    const tasksHref = root + "pages/tasks.html" + (activeProjectId ? "?project_id=" + encodeURIComponent(activeProjectId) : "");
    footer.innerHTML =
      '<div class="container footer-inner">' +
      "<div>© " +
      new Date().getFullYear() +
      " " +
      safeEsc(appName) +
      " · Nhóm thực tập sinh viên CNTT PTIT</div>" +
      '<div class="footer-links">' +
      '<a href="' + root + 'index.html">Trang chủ</a>' +
      '<a href="' + root + 'pages/projects.html">Dự án của tôi</a>' +
      '<a href="' + tasksHref + '">Nhiệm vụ</a>' +
      "</div>" +
      "</div>";
  }
}

renderLayout();
