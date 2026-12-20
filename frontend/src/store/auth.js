import { reactive } from "vue";
import api, { TOKEN_KEY, USER_KEY } from "../services/api";

function loadStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    localStorage.removeItem(USER_KEY);
    return null;
  }
}

export function getDashboardPath(role) {
  if (role === "admin") return "/admin/dashboard";
  if (role === "staff") return "/staff/dashboard";
  return "/user/dashboard";
}

export const auth = reactive({
  user: loadStoredUser(),
  token: localStorage.getItem(TOKEN_KEY) || null,
  hydrated: false,

  get isAuthenticated() {
    return Boolean(this.token && this.user);
  },

  get role() {
    return this.user?.role || null;
  },

  setSession(token, user) {
    this.token = token;
    this.user = user;
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  },

  clearSession() {
    this.token = null;
    this.user = null;
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },

  async login(identifier, password, role = null) {
    const payload = { identifier, password, ...(role ? { role } : {}) };
    const data = await api.post("/auth/login", payload);
    if (role && data.user?.role !== role) {
      throw new Error("Selected role does not match this account.");
    }
    this.setSession(data.access_token, data.user);
    this.hydrated = true;
    return data.user;
  },

  async register(payload) {
    return api.post("/auth/register", payload);
  },

  async logout() {
    if (this.token) {
      try {
        await api.post("/auth/logout", {});
      } catch {
        // Proceed with local cleanup even if token already expired on the server.
      }
    }
    this.clearSession();
  },

  async hydrate() {
    const storedToken = localStorage.getItem(TOKEN_KEY);
    if (!storedToken) {
      this.clearSession();
      this.hydrated = true;
      return null;
    }

    this.token = storedToken;
    try {
      const data = await api.get("/auth/me");
      const freshUser = data?.user || data;
      this.setSession(storedToken, freshUser);
      return freshUser;
    } catch {
      this.clearSession();
      return null;
    } finally {
      this.hydrated = true;
    }
  },
});

export default auth;
