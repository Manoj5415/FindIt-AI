// Thin API client. Base URL comes from VITE_API_URL, defaults to the local backend.
const API = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
export const API_ORIGIN = API.replace(/\/api\/?$/, "");

export function imgUrl(path) {
  if (!path) return "";
  if (path.startsWith("http")) return path;
  return `${API_ORIGIN}${path.startsWith("/") ? path : "/" + path}`;
}

function token() {
  return localStorage.getItem("findit_token") || "";
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const t = token();
  if (t) headers.Authorization = `Bearer ${t}`;
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.body);
  }
  const res = await fetch(`${API}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  health: () => request("/health"),
  categories: () => request("/items/categories"),
  login: (email, password) => request("/auth/login", { method: "POST", body: { email, password } }),
  register: (payload) => request("/auth/register", { method: "POST", body: payload }),
  me: () => request("/auth/me"),
  listItems: (params = {}) => {
    const qs = new URLSearchParams(
      Object.fromEntries(Object.entries(params).filter(([, v]) => v !== "" && v != null))
    );
    return request(`/items?${qs}`);
  },
  getItem: (id) => request(`/items/${id}`),
  createItem: (formData) => request("/items", { method: "POST", body: formData }),
  myItems: () => request("/items/mine"),
  setItemStatus: (id, status) => request(`/items/${id}/status`, { method: "PATCH", body: { status } }),
  getMatches: (id) => request(`/items/${id}/matches`),
  getQuestions: (id) => request(`/items/${id}/verification-questions`),
  createClaim: (itemId, payload) => request(`/items/${itemId}/claim`, { method: "POST", body: payload }),
  myClaims: () => request("/claims/mine"),
  incomingClaims: () => request("/claims/incoming"),
  attachProof: (claimId, formData) => request(`/claims/${claimId}/proof`, { method: "POST", body: formData }),
  claimMessages: (claimId) => request(`/claims/${claimId}/messages`),
  sendMessage: (claimId, body) => request(`/claims/${claimId}/messages`, { method: "POST", body: { body } }),
  adminClaimMessages: (claimId) => request(`/admin/claims/${claimId}/messages`),
  notifications: () => request("/notifications"),
  unreadCount: () => request("/notifications/unread-count"),
  readNotification: (id) => request(`/notifications/${id}/read`, { method: "PATCH" }),
  readAllNotifications: () => request("/notifications/read-all", { method: "POST" }),
  adminStats: () => request("/admin/stats"),
  adminClaims: () => request("/admin/claims"),
  adminItems: (status) => request(`/admin/items${status ? `?status_filter=${status}` : ""}`),
  decideClaim: (id, action, admin_note = "") =>
    request(`/admin/claims/${id}`, { method: "PATCH", body: { action, admin_note } }),
  markReturned: (itemId, handover_code) =>
    request(`/admin/items/${itemId}/return`, { method: "POST", body: { handover_code } }),
  // Loyalty
  loyaltyBalance: () => request("/loyalty/balance"),
  loyaltyCoupons: () => request("/loyalty/coupons"),
  loyaltyRedeem: (code) => request("/loyalty/redeem", { method: "POST", body: { coupon_code: code } }),
  loyaltyRedemptions: () => request("/loyalty/redemptions"),
};

export function saveSession({ access_token, user }) {
  localStorage.setItem("findit_token", access_token);
  localStorage.setItem("findit_user", JSON.stringify(user));
}
export function clearSession() {
  localStorage.removeItem("findit_token");
  localStorage.removeItem("findit_user");
}
export function storedUser() {
  try {
    return JSON.parse(localStorage.getItem("findit_user") || "null");
  } catch {
    return null;
  }
}
