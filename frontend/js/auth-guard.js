/**
 * University AMS — Reusable Auth & RBAC Route Guard
 * Include on every protected dashboard page inside <head> or before page scripts.
 */
(function () {
  const ROLE_HOME = {
    HR: "hr-dashboard.html",
    VC: "vc-dashboard.html",
    FINANCE: "finance-dashboard.html",
    HOD: "hod-dashboard.html",
    CHANCELLOR: "chancellor-dashboard.html",
    REGISTRAR: "registrar-dashboard.html",
    FACULTY: "employee-portal.html",
    EMPLOYEE: "employee-portal.html",
    SUPER_ADMIN: "hr-dashboard.html"
  };

  // Which roles are permitted on each dashboard page
  const PAGE_ACCESS = {
    "hr-dashboard.html": ["HR", "VC", "CHANCELLOR", "SUPER_ADMIN"],
    "finance-dashboard.html": ["FINANCE", "HR", "VC", "CHANCELLOR", "SUPER_ADMIN"],
    "hod-dashboard.html": ["HOD", "VC", "REGISTRAR", "CHANCELLOR", "SUPER_ADMIN"],
    "vc-dashboard.html": ["VC", "CHANCELLOR", "SUPER_ADMIN"],
    "registrar-dashboard.html": ["REGISTRAR", "VC", "CHANCELLOR", "SUPER_ADMIN"],
    "chancellor-dashboard.html": ["CHANCELLOR", "VC", "SUPER_ADMIN"],
    "employee-portal.html": [
      "EMPLOYEE",
      "FACULTY",
      "HOD",
      "HR",
      "FINANCE",
      "REGISTRAR",
      "VC",
      "CHANCELLOR",
      "SUPER_ADMIN"
    ]
  };

  const token = localStorage.getItem("ams_token");
  const rawUser = localStorage.getItem("ams_user");

  // 1. Check if token exists
  if (!token || !rawUser) {
    window.location.replace("login.html");
    return;
  }

  let user;
  try {
    user = JSON.parse(rawUser);
  } catch {
    localStorage.removeItem("ams_token");
    localStorage.removeItem("ams_user");
    window.location.replace("login.html");
    return;
  }

  // 2. Verify role access for the current page
  const currentPage = window.location.pathname.split("/").pop() || "";
  const allowedRoles = PAGE_ACCESS[currentPage];

  if (allowedRoles && !allowedRoles.includes(user.role_code)) {
    const home = ROLE_HOME[user.role_code] || "login.html";
    alert(`Access denied for role ${user.role_code}. Redirecting to your dashboard.`);
    window.location.replace(home);
    return;
  }

  // 3. Expose shared helpers globally for dashboards
  window.AMS_USER = user;
  window.AMS_TOKEN = token;

  window.logout = function () {
    localStorage.removeItem("ams_token");
    localStorage.removeItem("ams_user");
    window.location.href = "login.html";
  };

  window.authFetch = async function (url, options = {}) {
    const headers = Object.assign({}, options.headers || {}, {
      Authorization: `Bearer ${token}`
    });
    const res = await fetch(url, Object.assign({}, options, { headers }));
    if (res.status === 401) {
      window.logout();
      throw new Error("Session expired. Please sign in again.");
    }
    return res;
  };
})();