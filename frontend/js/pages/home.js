// Trang chủ Cinematic: kiểm tra API, banner đăng nhập, hiệu ứng spotlight, chuyển cảnh & storyboard

const WORKFLOW_SCENES = [
  {
    badge: "Bước 01 · Xác thực & Bảo vệ phiên",
    title: "Đăng nhập JWT & Auth Guard tự động",
    desc: "Kiểm tra tài khoản qua bcrypt và cấp cặp Access/Refresh Token. Auth Guard tự động điều hướng về login.html kèm URL redirect khi người dùng chưa đăng nhập.",
    pills: ["POST /api/auth/login", "JWT Bearer Token", "Tài khoản Demo 1-Click"],
    href: "pages/login.html",
    cta: "Mở trang Đăng nhập"
  },
  {
    badge: "Bước 02 · Khởi tạo & Điều phối đồ án",
    title: "Quản lý Dự án, Tìm kiếm & Xóa hàng loạt",
    desc: "Tạo đồ án với ràng buộc hạn chót >= ngày bắt đầu, tìm kiếm debounce 250ms, lọc theo dự án của tôi, phân trang chuẩn REST API và chế độ chọn xóa nhiều dự án.",
    pills: ["GET / POST / PATCH / DELETE /api/projects", "Batch Delete Modal", "Empty & Error State"],
    href: "pages/projects.html",
    cta: "Vào Dự án của tôi"
  },
  {
    badge: "Bước 03 · Cộng tác & Bảo mật quyền hạn",
    title: "Quản lý Thành viên & Phân quyền RBAC",
    desc: "Chủ dự án thêm thành viên nhanh theo email có gợi ý tự động và điều chỉnh vai trò. Thành viên thường chỉ được xem, mọi hành vi vượt quyền bị API chặn với HTTP 403.",
    pills: ["Owner / Admin / Member / Viewer", "HTTP 403 Forbidden Guard", "Đồng bộ Assignee"],
    href: "pages/members.html",
    cta: "Xem Thành viên dự án"
  },
  {
    badge: "Bước 04 · Theo dõi tiến độ trực quan",
    title: "Bảng Kanban Kéo thả 4 cột & Chế độ Bảng",
    desc: "Kéo thả thẻ công việc qua 4 trạng thái Cần làm -> Đang làm -> Chờ duyệt -> Hoàn thành đồng bộ tức thì với Backend, kết hợp bộ lọc theo trạng thái, ưu tiên và người nhận.",
    pills: ["Drag & Drop Kanban", "PATCH /api/tasks/{id}/status", "Hero Progress Metrics"],
    href: "pages/tasks.html",
    cta: "Mở Bảng Kanban"
  },
  {
    badge: "Bước 05 · Cá nhân hóa & An toàn tài khoản",
    title: "Cập nhật Hồ sơ, Avatar & Đổi mật khẩu",
    desc: "Chỉnh sửa thông tin sinh viên, tải lên ảnh đại diện multipart với kiểm tra định dạng/dung lượng và đổi mật khẩu có thanh đo độ mạnh mật khẩu.",
    pills: ["PUT /api/users/me", "Upload Avatar <= 5MB", "POST /api/users/change-password"],
    href: "pages/profile.html",
    cta: "Mở Hồ sơ cá nhân"
  }
];

async function checkHealth() {
  const box = document.getElementById("health-status");
  const heroLabel = document.getElementById("hero-health-label");
  const heroDot = document.getElementById("hero-pulse-dot");
  const recheckBtn = document.getElementById("btn-recheck");

  if (recheckBtn) recheckBtn.classList.add("is-spinning");

  if (box) {
    box.className = "status status-loading";
    box.textContent = "Đang kiểm tra kết nối Backend...";
  }
  if (heroLabel) {
    heroLabel.textContent = "Student Project Hub · PTIT · Đang kiểm tra kết nối...";
  }
  if (heroDot) {
    heroDot.style.background = "#f59e0b";
  }

  try {
    const res = await api.get("/health");
    const appName = res.data?.app_name || CONFIG.APP_NAME;
    const env = res.data?.environment || "development";
    const statusText = res.data?.status || "healthy";

    if (box) {
      box.className = "status status-ok";
      box.textContent = `✅ Backend kết nối thành công (${statusText}) · Môi trường: ${env} · Dịch vụ: ${appName}`;
    }
    if (heroLabel) {
      heroLabel.textContent = `Student Project Hub · PTIT · API Trực tuyến (${statusText})`;
    }
    if (heroDot) {
      heroDot.style.background = "#22c55e";
    }
  } catch (err) {
    if (box) {
      box.className = "status status-error";
      box.textContent = `❌ Chưa kết nối được Backend: ${err.message}`;
    }
    if (heroLabel) {
      heroLabel.textContent = "Student Project Hub · PTIT · Chế độ xem ngoại tuyến";
    }
    if (heroDot) {
      heroDot.style.background = "#ef4444";
    }
  } finally {
    if (recheckBtn) {
      setTimeout(() => recheckBtn.classList.remove("is-spinning"), 420);
    }
  }
}

function updateAuthBanner() {
  const container = document.getElementById("home-auth-banner");
  if (!container) return;

  if (typeof auth !== "undefined" && auth.isAuthenticated && auth.isAuthenticated()) {
    const user = auth.getUser();
    const name = (user && (user.full_name || user.email)) || "Sinh viên";
    container.innerHTML = `
      <div style="padding: 13px 16px; background: #ecfdf5; border: 1px solid #a7f3d0; border-radius: 10px; margin-top: 14px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;">
        <div>
          <span style="color: #065f46; font-weight: 600;">👋 Chào mừng ${escapeHtml(name)}!</span>
          <span style="color: #047857; font-size: 13px; margin-left: 6px;">(Đã đăng nhập, token hợp lệ)</span>
        </div>
        <div style="display: flex; gap: 8px;">
          <a href="pages/projects.html" class="btn btn-primary btn-small" data-cinema-nav>Vào Dự án của tôi &rarr;</a>
          <button type="button" class="btn btn-small btn-danger" onclick="auth.logout()">Đăng xuất</button>
        </div>
      </div>
    `;
  } else {
    container.innerHTML = `
      <div style="padding: 13px 16px; background: #fffbeb; border: 1px solid #fde68a; border-radius: 10px; margin-top: 14px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;">
        <span style="color: #92400e; font-size: 13.5px;">🔒 Bạn chưa đăng nhập. Vui lòng đăng nhập để truy cập trang quản lý dự án.</span>
        <a href="pages/login.html" class="btn btn-primary btn-small" data-cinema-nav>Đăng nhập ngay</a>
      </div>
    `;
  }
}

/* ---------- Hero Mouse Spotlight & 3D Workspace Parallax ---------- */
function initHeroInteractions() {
  const hero = document.getElementById("hero-stage");
  const card = document.getElementById("hero-stage-card");
  if (!hero) return;

  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) return;

  hero.addEventListener("pointermove", (e) => {
    const rect = hero.getBoundingClientRect();
    const xPct = ((e.clientX - rect.left) / rect.width) * 100;
    const yPct = ((e.clientY - rect.top) / rect.height) * 100;
    hero.style.setProperty("--mx", xPct.toFixed(2) + "%");
    hero.style.setProperty("--my", yPct.toFixed(2) + "%");

    if (card && window.innerWidth > 960) {
      const dx = (e.clientX - (rect.left + rect.width * 0.7)) / (rect.width * 0.4);
      const dy = (e.clientY - (rect.top + rect.height * 0.5)) / (rect.height * 0.5);
      const ry = Math.max(-6, Math.min(6, dx * 4.5));
      const rx = Math.max(-5, Math.min(5, -dy * 4));
      card.style.setProperty("--rx", rx.toFixed(2) + "deg");
      card.style.setProperty("--ry", ry.toFixed(2) + "deg");
    }
  });

  hero.addEventListener("pointerleave", () => {
    if (card) {
      card.style.setProperty("--rx", "1.5deg");
      card.style.setProperty("--ry", "-3deg");
    }
  });

  document.querySelectorAll("[data-spotlight-card]").forEach((el) => {
    el.addEventListener("pointermove", (e) => {
      const r = el.getBoundingClientRect();
      const cx = e.clientX - r.left;
      const cy = e.clientY - r.top;
      el.style.setProperty("--cx", cx + "px");
      el.style.setProperty("--cy", cy + "px");
    });
  });
}

/* ---------- Header Elevation on Scroll ---------- */
function initHeaderScrollState() {
  const header = document.getElementById("app-header");
  if (!header) return;
  const sync = () => {
    header.classList.toggle("is-scrolled", window.scrollY > 18);
  };
  sync();
  window.addEventListener("scroll", sync, { passive: true });
}

/* ---------- Scroll Reveal & Animated Counters ---------- */
function animateMetricValue(el) {
  if (el.dataset.counted === "1") return;
  el.dataset.counted = "1";
  const target = Number(el.dataset.countTo || 0);
  const suffix = el.dataset.suffix || "";
  if (!target) return;

  const duration = 850;
  const start = performance.now();
  const step = (now) => {
    const progress = Math.min(1, (now - start) / duration);
    const eased = 1 - Math.pow(1 - progress, 3);
    const current = Math.round(target * eased);
    el.textContent = current + suffix;
    if (progress < 1) {
      requestAnimationFrame(step);
    } else {
      el.textContent = target + suffix;
    }
  };
  requestAnimationFrame(step);
}

function initScrollReveals() {
  const nodes = Array.from(document.querySelectorAll(".reveal-stage"));
  if (nodes.length === 0) return;

  if (typeof IntersectionObserver === "undefined") {
    nodes.forEach((n) => {
      n.classList.add("is-visible");
      n.querySelectorAll("[data-count-to]").forEach(animateMetricValue);
    });
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          entry.target.querySelectorAll("[data-count-to]").forEach(animateMetricValue);
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.14, rootMargin: "0px 0px -30px 0px" }
  );

  nodes.forEach((n) => observer.observe(n));

  // Fallback an toàn: đảm bảo không khối nào bị kẹt ở opacity: 0 nếu observer chưa kịp kích hoạt
  setTimeout(() => {
    nodes.forEach((n) => {
      if (!n.classList.contains("is-visible")) {
        n.classList.add("is-visible");
        n.querySelectorAll("[data-count-to]").forEach(animateMetricValue);
      }
    });
  }, 550);
}

/* ---------- Interactive 5-Chapter Workflow Storyboard ---------- */
function initStoryboard() {
  const container = document.getElementById("workflow-storyboard");
  const viewport = document.getElementById("storyboard-viewport");
  const tabs = Array.from(document.querySelectorAll(".storyboard-tab"));
  const hint = document.getElementById("storyboard-hint");
  if (!container || !viewport || tabs.length === 0) return;

  let activeIdx = 0;
  let timerId = null;
  let isPaused = false;

  const renderScene = (idx) => {
    activeIdx = ((idx % WORKFLOW_SCENES.length) + WORKFLOW_SCENES.length) % WORKFLOW_SCENES.length;
    const scene = WORKFLOW_SCENES[activeIdx];
    const safeEsc = typeof escapeHtml === "function" ? escapeHtml : (v) => String(v || "");

    tabs.forEach((tab, i) => {
      const active = i === activeIdx;
      tab.classList.remove("is-active", "is-paused");
      tab.setAttribute("aria-selected", active ? "true" : "false");
      if (active) {
        // Trigger CSS progress animation restart
        void tab.offsetWidth;
        tab.classList.add("is-active");
        if (isPaused) tab.classList.add("is-paused");
      }
    });

    const pillsHtml = scene.pills
      .map((p) => `<span class="storyboard-scene-pill">${safeEsc(p)}</span>`)
      .join("");

    viewport.innerHTML = `
      <div class="storyboard-scene">
        <div class="storyboard-scene-copy">
          <span class="storyboard-scene-badge">${safeEsc(scene.badge)}</span>
          <h3>${safeEsc(scene.title)}</h3>
          <p>${safeEsc(scene.desc)}</p>
          <div class="storyboard-scene-pills">${pillsHtml}</div>
        </div>
        <div class="storyboard-scene-cta">
          <a href="${safeEsc(scene.href)}" class="btn-cinema-primary" data-cinema-nav>
            <span>${safeEsc(scene.cta)}</span>
            <span aria-hidden="true">&rarr;</span>
          </a>
        </div>
      </div>
    `;
  };

  const restartAutoCycle = () => {
    clearInterval(timerId);
    if (isPaused) return;
    timerId = setInterval(() => {
      renderScene(activeIdx + 1);
    }, 5000);
  };

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const idx = Number(tab.dataset.sceneIdx || 0);
      isPaused = true;
      if (hint) hint.textContent = "Đang xem chế độ thủ công · Bấm bước khác để chuyển cảnh";
      renderScene(idx);
      clearInterval(timerId);
    });
  });

  container.addEventListener("mouseenter", () => {
    if (!isPaused) {
      tabs.forEach((t) => t.classList.add("is-paused"));
      clearInterval(timerId);
    }
  });

  container.addEventListener("mouseleave", () => {
    if (!isPaused) {
      renderScene(activeIdx);
      restartAutoCycle();
    }
  });

  renderScene(0);
  restartAutoCycle();
}

/* ---------- Smooth Cinematic Curtain Transition Between Pages ---------- */
function initPageExitTransitions() {
  const curtain = document.getElementById("cinematic-curtain");
  if (!curtain) return;

  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) return;

  document.addEventListener("click", (e) => {
    const link = e.target.closest("a[data-cinema-nav], #app-header a.nav-link, #app-header a.user-profile-link");
    if (!link) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;

    const href = link.getAttribute("href");
    if (!href || href.startsWith("#") || href.startsWith("javascript:")) return;

    e.preventDefault();
    curtain.classList.add("is-leaving");
    setTimeout(() => {
      window.location.href = href;
    }, 240);
  });

  window.addEventListener("pageshow", () => {
    curtain.classList.remove("is-leaving");
  });
}

/* ---------- Init ---------- */
const apiUrlEl = document.getElementById("api-url");
if (apiUrlEl) {
  apiUrlEl.textContent = CONFIG.API_BASE_URL;
}

const btnRecheck = document.getElementById("btn-recheck");
if (btnRecheck) {
  btnRecheck.addEventListener("click", checkHealth);
}

checkHealth();
updateAuthBanner();
initHeroInteractions();
initHeaderScrollState();
initScrollReveals();
initStoryboard();
initPageExitTransitions();
