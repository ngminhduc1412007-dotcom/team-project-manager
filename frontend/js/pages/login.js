// ==========================================================
// TRANG XÁC THỰC (LOGIN.JS)
// Gộp Đăng nhập & Đăng ký: mặc định Đăng nhập, chưa có tài khoản thì chuyển sang Đăng ký
// ==========================================================

// 1. Các phần tử chuyển đổi giữa 2 màn hình
const loginSection = document.getElementById("login-section");
const registerSection = document.getElementById("register-section");
const linkShowRegister = document.getElementById("link-show-register");
const linkShowLogin = document.getElementById("link-show-login");
const tabShowLogin = document.getElementById("tab-show-login");
const tabShowRegister = document.getElementById("tab-show-register");
const authInlineNotice = document.getElementById("auth-inline-notice");

// Form Đăng nhập
const loginForm = document.getElementById("login-form");
const loginEmailInput = document.getElementById("login-email");
const loginPasswordInput = document.getElementById("login-password");
const loginEmailError = document.getElementById("login-email-error");
const loginPasswordError = document.getElementById("login-password-error");
const btnLogin = document.getElementById("btn-login");
const btnQuickFill = document.getElementById("btn-quick-fill");

// Form Đăng ký
const regForm = document.getElementById("register-form");
const regFullnameInput = document.getElementById("reg-fullname");
const regEmailInput = document.getElementById("reg-email");
const regPasswordInput = document.getElementById("reg-password");
const regConfirmInput = document.getElementById("reg-confirm");
const regFullnameError = document.getElementById("reg-fullname-error");
const regEmailError = document.getElementById("reg-email-error");
const regPasswordError = document.getElementById("reg-password-error");
const regConfirmError = document.getElementById("reg-confirm-error");
const regStrengthFill = document.getElementById("reg-strength-fill");
const regStrengthText = document.getElementById("reg-strength-text");
const btnRegister = document.getElementById("btn-register");

// ---------- 2. CHỨC NĂNG CHUYỂN ĐỔI GIAO DIỆN ----------
function syncAuthTabs(mode) {
  const isReg = mode === "register";
  if (tabShowLogin) {
    tabShowLogin.classList.toggle("is-active", !isReg);
    tabShowLogin.setAttribute("aria-selected", !isReg ? "true" : "false");
  }
  if (tabShowRegister) {
    tabShowRegister.classList.toggle("is-active", isReg);
    tabShowRegister.setAttribute("aria-selected", isReg ? "true" : "false");
  }
}

function replayPanelAnim(panelEl) {
  if (!panelEl) return;
  panelEl.classList.remove("auth-panel-anim");
  void panelEl.offsetWidth;
  panelEl.classList.add("auth-panel-anim");
}

function switchToRegister() {
  loginSection.style.display = "none";
  registerSection.style.display = "block";
  replayPanelAnim(registerSection);
  syncAuthTabs("register");
  document.title = "Đăng ký | " + CONFIG.APP_NAME;
  window.location.hash = "register";
  regFullnameInput.focus();
}

function switchToLogin() {
  registerSection.style.display = "none";
  loginSection.style.display = "block";
  replayPanelAnim(loginSection);
  syncAuthTabs("login");
  document.title = "Đăng nhập | " + CONFIG.APP_NAME;
  history.replaceState(null, null, window.location.pathname + window.location.search);
  loginEmailInput.focus();
}

if (linkShowRegister) linkShowRegister.addEventListener("click", switchToRegister);
if (linkShowLogin) linkShowLogin.addEventListener("click", switchToLogin);
if (tabShowRegister) tabShowRegister.addEventListener("click", switchToRegister);
if (tabShowLogin) tabShowLogin.addEventListener("click", switchToLogin);

// Bật/tắt hiển thị mật khẩu
document.querySelectorAll(".pw-toggle-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const targetId = btn.dataset.togglePw;
    const input = targetId ? document.getElementById(targetId) : null;
    if (!input) return;
    const isHidden = input.type === "password";
    input.type = isHidden ? "text" : "password";
    btn.setAttribute("aria-pressed", isHidden ? "true" : "false");
    btn.innerHTML = isHidden
      ? '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line></svg>'
      : '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>';
  });
});

// Thanh đo độ mạnh mật khẩu lúc đăng ký
function updateRegStrength(pw) {
  if (!regStrengthFill || !regStrengthText) return;
  if (!pw) {
    regStrengthFill.style.width = "0%";
    regStrengthFill.style.background = "#e2e8f0";
    regStrengthText.textContent = "Độ mạnh mật khẩu: Chưa nhập";
    regStrengthText.style.color = "var(--color-muted)";
    return;
  }
  let score = 0;
  if (pw.length >= 8) score++;
  if (/[A-Z]/.test(pw)) score++;
  if (/[a-z]/.test(pw)) score++;
  if (/[0-9]/.test(pw)) score++;
  if (/[^A-Za-z0-9\s]/.test(pw)) score++;

  if (score <= 2) {
    regStrengthFill.style.width = "34%";
    regStrengthFill.style.background = "#dc2626";
    regStrengthText.textContent = "Độ mạnh: Yếu (cần 8+ ký tự, hoa, thường, số, ký tự đặc biệt)";
    regStrengthText.style.color = "#dc2626";
  } else if (score <= 4) {
    regStrengthFill.style.width = "68%";
    regStrengthFill.style.background = "#d97706";
    regStrengthText.textContent = "Độ mạnh: Trung bình (hãy thêm đủ 4 nhóm ký tự)";
    regStrengthText.style.color = "#d97706";
  } else {
    regStrengthFill.style.width = "100%";
    regStrengthFill.style.background = "#16a34a";
    regStrengthText.textContent = "Độ mạnh: Mạnh (đạt chuẩn bảo mật)";
    regStrengthText.style.color = "#16a34a";
  }
}

if (regPasswordInput) {
  regPasswordInput.addEventListener("input", (e) => {
    updateRegStrength(e.target.value);
  });
}

// Tự động mở form Đăng ký nếu URL có chứa #register
if (window.location.hash === "#register") {
  switchToRegister();
}

function showInlineNotice(msg, variant) {
  if (!authInlineNotice) return;
  authInlineNotice.textContent = msg;
  authInlineNotice.className = "auth-inline-notice is-visible " + (variant || "is-info");
}

function sanitizeRedirectTarget(rawTarget) {
  if (!rawTarget || typeof rawTarget !== "string") return "";
  const trimmed = rawTarget.trim();
  if (!trimmed) return "";
  // Chặn open redirect (//evil.com, http://evil.com, javascript:...)
  if (trimmed.startsWith("//") || /^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)) {
    try {
      const parsed = new URL(trimmed, window.location.origin);
      if (parsed.origin !== window.location.origin) return "";
      return parsed.pathname + parsed.search + parsed.hash;
    } catch {
      return "";
    }
  }
  return trimmed;
}

// ---------- 2.1. XỬ LÝ TRẠNG THÁI URL (LOGOUT / AUTH REQUIRED / AUTO REDIRECT) ----------
(function handleInitialAuthState() {
  const urlParams = new URLSearchParams(window.location.search);

  // Tự động nạp lại bản mới nếu trình duyệt lỡ hiển thị bản login.html cũ từ cache
  if (!document.querySelector(".auth-shell")) {
    let alreadyReloaded = false;
    try {
      alreadyReloaded = sessionStorage.getItem("sph_login_reloaded") === "1";
      if (!alreadyReloaded) {
        if (urlParams.get("logout") === "true" || urlParams.has("_logout")) {
          sessionStorage.setItem("sph_logout_toast", "1");
        }
        sessionStorage.setItem("sph_login_reloaded", "1");
      }
    } catch {}
    if (!alreadyReloaded) {
      window.location.replace(window.location.pathname + "?_v=" + Date.now());
      return;
    }
  } else {
    try {
      sessionStorage.removeItem("sph_login_reloaded");
    } catch {}
  }

  let hasLogoutFlag = false;
  try {
    hasLogoutFlag = sessionStorage.getItem("sph_logout_toast") === "1";
  } catch {}

  const isLogout =
    urlParams.get("logout") === "true" || urlParams.has("_logout") || hasLogoutFlag;
  const reason = urlParams.get("reason");
  const redirectTarget = sanitizeRedirectTarget(urlParams.get("redirect"));

  if (isLogout) {
    try {
      sessionStorage.removeItem("sph_logout_toast");
    } catch {}
    showToast("Đã đăng xuất thành công khỏi hệ thống!", "info");
    showInlineNotice("Bạn đã đăng xuất an toàn khỏi phiên làm việc.", "is-info");
    // Xóa param tạm khỏi URL để tránh báo lại khi người dùng F5
    const cleanUrl =
      window.location.pathname +
      (redirectTarget ? "?redirect=" + encodeURIComponent(redirectTarget) : "");
    history.replaceState(null, null, cleanUrl);
  } else if (reason === "session_expired") {
    const msg = "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.";
    showToast(msg, "warning");
    showInlineNotice(msg, "is-warning");
  } else if (reason === "auth_required") {
    const msg = "Vui lòng đăng nhập để truy cập trang Dự án và Bảng Nhiệm vụ!";
    showToast(msg, "error");
    showInlineNotice(msg, "is-warning");
  } else if (typeof auth !== "undefined" && auth.isAuthenticated && auth.isAuthenticated()) {
    // Nếu người dùng đã đăng nhập từ trước và không phải vừa bấm đăng xuất -> chuyển thẳng vào trang dự án
    auth.redirectIfAuth();
  } else if (urlParams.has("_v") || urlParams.has("_t")) {
    const cleanUrl =
      window.location.pathname +
      (redirectTarget ? "?redirect=" + encodeURIComponent(redirectTarget) : "");
    history.replaceState(null, null, cleanUrl);
  }
})();

// ---------- 3. XÓA BÁO LỖI KHI GÕ PHÍM ----------
[loginEmailInput, loginPasswordInput, regFullnameInput, regEmailInput, regPasswordInput, regConfirmInput].forEach((input) => {
  input.addEventListener("input", () => {
    input.classList.remove("is-invalid");
    const err = input.parentElement.querySelector(".form-error");
    if (err) err.classList.remove("is-visible");
  });
});

// ---------- 4. VALIDATE & XỬ LÝ ĐĂNG NHẬP ----------
function validateLogin() {
  let isValid = true;
  const email = loginEmailInput.value.trim();
  const password = loginPasswordInput.value;

  if (!email) {
    loginEmailInput.classList.add("is-invalid");
    loginEmailError.textContent = "Vui lòng nhập địa chỉ email";
    loginEmailError.classList.add("is-visible");
    isValid = false;
  } else if (!email.includes("@") || !email.includes(".")) {
    loginEmailInput.classList.add("is-invalid");
    loginEmailError.textContent = "Email không đúng định dạng (VD: ten@ptit.edu.vn)";
    loginEmailError.classList.add("is-visible");
    isValid = false;
  } else {
    loginEmailInput.classList.remove("is-invalid");
    loginEmailError.classList.remove("is-visible");
  }

  if (!password) {
    loginPasswordInput.classList.add("is-invalid");
    loginPasswordError.textContent = "Vui lòng nhập mật khẩu";
    loginPasswordError.classList.add("is-visible");
    isValid = false;
  } else if (password.length < 8) {
    loginPasswordInput.classList.add("is-invalid");
    loginPasswordError.textContent = "Mật khẩu phải có tối thiểu 8 ký tự";
    loginPasswordError.classList.add("is-visible");
    isValid = false;
  } else {
    loginPasswordInput.classList.remove("is-invalid");
    loginPasswordError.classList.remove("is-visible");
  }

  return isValid;
}

loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!validateLogin()) return;

  btnLogin.disabled = true;
  btnLogin.textContent = "Đang đăng nhập...";

  const email = loginEmailInput.value.trim();
  const password = loginPasswordInput.value;

  try {
    const res = await api.post("/auth/login", { email, password });
    const payload = res.data || res;
    const token = payload?.access_token || payload?.token;
    const refreshToken = payload?.refresh_token;
    const user = payload?.user || res.user;

    if (!token) {
      throw new Error("Máy chủ không trả về token xác thực hợp lệ.");
    }

    // 1. LƯU TOKEN, REFRESH TOKEN VÀ USER VÀO LOCALSTORAGE
    auth.setToken(token);
    if (refreshToken && typeof auth.setRefreshToken === "function") {
      auth.setRefreshToken(refreshToken);
    }
    if (user) {
      auth.setUser(user);
    }

    showToast("Đăng nhập thành công!", "success");

    // 2. Chuyển hướng an toàn cùng nguồn gốc
    const urlParams = new URLSearchParams(window.location.search);
    const safeRedirect = sanitizeRedirectTarget(urlParams.get("redirect"));

    setTimeout(() => {
      if (safeRedirect) {
        window.location.href = safeRedirect;
      } else {
        window.location.href = "projects.html";
      }
    }, 500);
  } catch (err) {
    showToast(err.message || "Đăng nhập thất bại.", "error");
  } finally {
    btnLogin.disabled = false;
    btnLogin.textContent = "Đăng nhập";
  }
});

// Điền nhanh tài khoản mẫu
if (btnQuickFill) {
  btnQuickFill.addEventListener("click", () => {
    loginEmailInput.value = "sinhvien1@example.com";
    loginPasswordInput.value = "password123";
    loginEmailInput.classList.remove("is-invalid");
    loginEmailError.classList.remove("is-visible");
    loginPasswordInput.classList.remove("is-invalid");
    loginPasswordError.classList.remove("is-visible");
  });
}

// ---------- 5. VALIDATE & XỬ LÝ ĐĂNG KÝ ----------
function validateRegister() {
  let isValid = true;
  const fullname = regFullnameInput.value.trim();
  const email = regEmailInput.value.trim();
  const password = regPasswordInput.value;
  const confirm = regConfirmInput.value;

  // 1. Họ tên
  if (!fullname) {
    regFullnameInput.classList.add("is-invalid");
    regFullnameError.textContent = "Vui lòng nhập họ và tên";
    regFullnameError.classList.add("is-visible");
    isValid = false;
  } else {
    regFullnameInput.classList.remove("is-invalid");
    regFullnameError.classList.remove("is-visible");
  }

  // 2. Email
  if (!email || !email.includes("@") || !email.includes(".")) {
    regEmailInput.classList.add("is-invalid");
    regEmailError.textContent = "Email không đúng định dạng (VD: ten@ptit.edu.vn)";
    regEmailError.classList.add("is-visible");
    isValid = false;
  } else {
    regEmailInput.classList.remove("is-invalid");
    regEmailError.classList.remove("is-visible");
  }

  // 3. Mật khẩu (bắt buộc mật khẩu mạnh: >= 8 ký tự, gồm chữ hoa, chữ thường, số và ký tự đặc biệt)
  const isStrongRegPassword =
    password &&
    password.length >= 8 &&
    /[A-Z]/.test(password) &&
    /[a-z]/.test(password) &&
    /[0-9]/.test(password) &&
    /[^A-Za-z0-9\s]/.test(password);

  if (!password) {
    regPasswordInput.classList.add("is-invalid");
    regPasswordError.textContent = "Vui lòng nhập mật khẩu";
    regPasswordError.classList.add("is-visible");
    isValid = false;
  } else if (!isStrongRegPassword) {
    regPasswordInput.classList.add("is-invalid");
    regPasswordError.textContent =
      "Mật khẩu quá yếu vui lòng chọn mật khẩu mạnh hơn! (Tối thiểu 8 ký tự, gồm chữ hoa, chữ thường, chữ số và ký tự đặc biệt)";
    regPasswordError.classList.add("is-visible");
    isValid = false;
  } else {
    regPasswordInput.classList.remove("is-invalid");
    regPasswordError.classList.remove("is-visible");
  }

  // 4. Xác nhận mật khẩu khớp
  if (!confirm) {
    regConfirmInput.classList.add("is-invalid");
    regConfirmError.textContent = "Vui lòng xác nhận lại mật khẩu";
    regConfirmError.classList.add("is-visible");
    isValid = false;
  } else if (confirm !== password) {
    regConfirmInput.classList.add("is-invalid");
    regConfirmError.textContent = "Mật khẩu nhập lại không khớp";
    regConfirmError.classList.add("is-visible");
    isValid = false;
  } else {
    regConfirmInput.classList.remove("is-invalid");
    regConfirmError.classList.remove("is-visible");
  }

  return isValid;
}

regForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!validateRegister()) return;

  btnRegister.disabled = true;
  btnRegister.textContent = "Đang tạo tài khoản...";

  const data = {
    full_name: regFullnameInput.value.trim(),
    email: regEmailInput.value.trim(),
    password: regPasswordInput.value,
    role: "STUDENT",
  };

  try {
    try {
      await api.post("/auth/register", data);
    } catch (apiErr) {
      const firstErr =
        Array.isArray(apiErr.data?.errors) && apiErr.data.errors.length > 0
          ? apiErr.data.errors[0]?.message || apiErr.data.errors[0]?.msg
          : null;
      throw new Error(firstErr || apiErr.data?.message || apiErr.message || "Đăng ký tài khoản thất bại.");
    }

    showToast("Đăng ký tài khoản thành công! Hãy đăng nhập.", "success");

    // Điền sẵn email vừa đăng ký vào form đăng nhập và chuyển sang form đăng nhập
    loginEmailInput.value = data.email;
    loginPasswordInput.value = "";
    loginEmailInput.classList.remove("is-invalid");
    loginEmailError.classList.remove("is-visible");

    setTimeout(() => {
      switchToLogin();
      loginPasswordInput.focus();
    }, 1000);
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btnRegister.disabled = false;
    btnRegister.textContent = "Đăng ký tài khoản";
  }
});
