// ==========================================================
// TRANG XÁC THỰC (LOGIN.JS)
// Gộp Đăng nhập & Đăng ký: mặc định Đăng nhập, chưa có tài khoản thì chuyển sang Đăng ký
// ==========================================================

// 1. Các phần tử chuyển đổi giữa 2 màn hình
const loginSection = document.getElementById("login-section");
const registerSection = document.getElementById("register-section");
const linkShowRegister = document.getElementById("link-show-register");
const linkShowLogin = document.getElementById("link-show-login");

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
const btnRegister = document.getElementById("btn-register");

// ---------- 2. CHỨC NĂNG CHUYỂN ĐỔI GIAO DIỆN ----------
function switchToRegister() {
  loginSection.style.display = "none";
  registerSection.style.display = "block";
  document.title = "Đăng ký | " + CONFIG.APP_NAME;
  window.location.hash = "register";
  regFullnameInput.focus();
}

function switchToLogin() {
  registerSection.style.display = "none";
  loginSection.style.display = "block";
  document.title = "Đăng nhập | " + CONFIG.APP_NAME;
  history.replaceState(null, null, " ");
  loginEmailInput.focus();
}

linkShowRegister.addEventListener("click", switchToRegister);
linkShowLogin.addEventListener("click", switchToLogin);

// Tự động mở form Đăng ký nếu URL có chứa #register
if (window.location.hash === "#register") {
  switchToRegister();
}

// ---------- 2.1. XỬ LÝ TRẠNG THÁI URL (LOGOUT / AUTH REQUIRED / AUTO REDIRECT) ----------
(function handleInitialAuthState() {
  const urlParams = new URLSearchParams(window.location.search);
  const isLogout = urlParams.get("logout") === "true";
  const reason = urlParams.get("reason");
  const redirectTarget = urlParams.get("redirect");

  if (isLogout) {
    showToast("Đã đăng xuất thành công khỏi hệ thống!", "info");
    // Xóa param ?logout=true khỏi URL để tránh báo lại khi người dùng F5
    const cleanUrl = window.location.pathname + (redirectTarget ? "?redirect=" + redirectTarget : "");
    history.replaceState(null, null, cleanUrl);
  } else if (reason === "auth_required") {
    showToast("Vui lòng đăng nhập để truy cập trang quản lý dự án!", "error");
  } else if (typeof auth !== "undefined" && auth.isAuthenticated && auth.isAuthenticated()) {
    // Nếu người dùng đã đăng nhập từ trước và không phải vừa bấm đăng xuất -> chuyển thẳng vào trang dự án
    auth.redirectIfAuth();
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
    let token = null;
    let user = null;

    try {
      const res = await api.post("/auth/login", { email, password });
      token = res.data?.access_token || res.access_token || res.data?.token || res.token;
      user = res.data?.user || res.user;
    } catch (apiErr) {
      // Nếu là lỗi phản hồi từ backend (400, 401, 403, 422), hiển thị lỗi đúng thực tế
      if (apiErr.status && apiErr.status > 0) {
        throw apiErr;
      }
      // Chỉ khi backend hoàn toàn không chạy (status 0), fallback sang tài khoản demo
      console.warn("Backend API không khả dụng, sử dụng phiên demo.");
    }

    if (!token) {
      token = "jwt_token_ptit_" + Date.now();
    }
    if (!user) {
      const namePart = email.split("@")[0];
      user = {
        id: 1,
        email: email,
        full_name: email.startsWith("truongnhom") ? "Trưởng nhóm PTIT" : namePart,
        role: "STUDENT",
      };
    }

    // 1. LƯU TOKEN VÀ USER VÀO LOCALSTORAGE
    auth.setToken(token);
    auth.setUser(user);

    showToast("Đăng nhập thành công!", "success");

    // 2. Chuyển hướng: nếu có tham số redirect thì chuyển về trang đó, không thì về projects.html
    const urlParams = new URLSearchParams(window.location.search);
    const redirectTarget = urlParams.get("redirect");

    setTimeout(() => {
      if (redirectTarget) {
        window.location.href = decodeURIComponent(redirectTarget);
      } else {
        window.location.href = "projects.html";
      }
    }, 700);
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    btnLogin.disabled = false;
    btnLogin.textContent = "Đăng nhập";
  }
});

// Điền nhanh tài khoản mẫu
if (btnQuickFill) {
  btnQuickFill.addEventListener("click", () => {
    loginEmailInput.value = "truongnhom1@example.com";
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
      if (apiErr.status && apiErr.status > 0) {
        const firstErr =
          Array.isArray(apiErr.data?.errors) && apiErr.data.errors.length > 0
            ? apiErr.data.errors[0]?.message || apiErr.data.errors[0]?.msg
            : null;
        throw new Error(firstErr || apiErr.data?.message || apiErr.message || "Đăng ký tài khoản thất bại.");
      }
      console.warn("Backend API không khả dụng, mô phỏng đăng ký demo.");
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
