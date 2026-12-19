function resolveApiBaseUrl(rawUrl) {
  const cleaned = (rawUrl || "http://localhost:5000").trim().replace(/\/+$/, "");
  return cleaned.endsWith("/api") ? cleaned : `${cleaned}/api`;
}

function normalizeEndpoint(endpoint) {
  const raw = (endpoint || "").trim();
  if (raw.startsWith("/api/")) return raw.slice(4);
  if (raw === "/api") return "";
  return raw.startsWith("/") ? raw : `/${raw}`;
}

const API_BASE_URL = resolveApiBaseUrl(import.meta.env.VITE_API_BASE_URL);

const TOKEN_KEY = "trekking_token";
const USER_KEY = "trekking_user";

let unauthorizedHandler = null;

export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = fn;
}

async function request(endpoint, options = {}) {
  const normalizedEndpoint = normalizeEndpoint(endpoint);
  const token = localStorage.getItem(TOKEN_KEY);
  const headers = { ...(options.headers || {}) };

  if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const config = {
    ...options,
    headers,
  };

  if (
    config.body &&
    typeof config.body === "object" &&
    !(config.body instanceof FormData)
  ) {
    config.body = JSON.stringify(config.body);
  }

  const response = await fetch(`${API_BASE_URL}${normalizedEndpoint}`, config);

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  } else {
    const text = await response.text();
    data = text ? { message: text } : {};
  }

  if (response.status === 401 && normalizedEndpoint !== "/auth/login") {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    if (unauthorizedHandler) {
      unauthorizedHandler();
    } else if (window.location.pathname !== "/login") {
      window.location.href = "/login";
    }
  }

  if (!response.ok) {
    const error = new Error(
      data?.message || data?.error || `Request failed (${response.status})`
    );
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

async function download(endpoint, fallbackFilename = "export.csv") {
  const token = localStorage.getItem(TOKEN_KEY);
  const headers = {};
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const normalizedEndpoint = normalizeEndpoint(endpoint);

  const response = await fetch(`${API_BASE_URL}${normalizedEndpoint}`, {
    method: "GET",
    headers,
  });

  if (response.status === 401) {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    if (unauthorizedHandler) {
      unauthorizedHandler();
    }
    throw new Error("Session expired. Please sign in again.");
  }

  if (!response.ok) {
    let errMsg = `Download failed (${response.status})`;
    try {
      const errJson = await response.json();
      errMsg = errJson?.message || errJson?.error || errMsg;
    } catch {
    }
    throw new Error(errMsg);
  }

  const disposition = response.headers.get("Content-Disposition") || "";
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match?.[1] || fallbackFilename;

  const blob = await response.blob();
  const blobUrl = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = blobUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(blobUrl);
  return filename;
}

export const api = {
  request,
  download,
  get: (endpoint, options = {}) => request(endpoint, { ...options, method: "GET" }),
  post: (endpoint, body, options = {}) =>
    request(endpoint, { ...options, method: "POST", body }),
  put: (endpoint, body, options = {}) =>
    request(endpoint, { ...options, method: "PUT", body }),
  patch: (endpoint, body, options = {}) =>
    request(endpoint, { ...options, method: "PATCH", body }),
  delete: (endpoint, options = {}) =>
    request(endpoint, { ...options, method: "DELETE" }),
};

export { TOKEN_KEY, USER_KEY };
export default api;
