<script setup>
import { onMounted, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import api from "../services/api";
import auth, { getDashboardPath } from "../store/auth";
import toast from "../store/toast";

const router = useRouter();
const route = useRoute();

const ROLE_TABS = [
  { id: "user", label: "Trekker", placeholder: "trekker@example.com or username" },
  { id: "staff", label: "Field Guide", placeholder: "guide@summitops.io or username" },
  { id: "admin", label: "Admin", placeholder: "admin@trekking.local or admin" },
];

const selectedRole = ref(ROLE_TABS[0]);
const identifier = ref("");
const password = ref("");
const rememberWorkstation = ref(false);
const showPassword = ref(false);
const loading = ref(false);
const errorMessage = ref("");
const registeredNotice = ref(route.query.registered === "1");

const liveStats = reactive({
  open_treks: 0,
  total_trekkers: 0,
  total_treks: 0,
});

const fieldErrors = reactive({
  identifier: "",
  password: "",
});

function selectRole(role) {
  selectedRole.value = role;
  errorMessage.value = "";
}

function validateIdentifier() {
  fieldErrors.identifier = identifier.value.trim()
    ? ""
    : "Please enter your username or email address.";
  return !fieldErrors.identifier;
}

function validatePassword() {
  fieldErrors.password = password.value
    ? ""
    : "Please enter your password.";
  return !fieldErrors.password;
}

async function handleSubmit() {
  errorMessage.value = "";
  registeredNotice.value = false;

  const okId = validateIdentifier();
  const okPw = validatePassword();
  if (!okId || !okPw) {
    document
      .getElementById(!okId ? "login-identifier" : "login-password")
      ?.focus();
    return;
  }

  loading.value = true;
  try {
    const user = await auth.login(
      identifier.value.trim(),
      password.value,
      selectedRole.value.id
    );
    toast.success(`Welcome back, ${user.full_name}!`);
    router.push(getDashboardPath(user.role));
  } catch (err) {
    errorMessage.value = err.message || "Unable to sign in.";
    toast.error(errorMessage.value);
  } finally {
    loading.value = false;
  }
}

async function loadTelemetry() {
  try {
    const data = await api.get("/public/stats");
    liveStats.open_treks = data.open_treks ?? 0;
    liveStats.total_trekkers = data.total_trekkers ?? 0;
    liveStats.total_treks = data.total_treks ?? 0;
  } catch {
    // Non-blocking decorative telemetry card.
  }
}

onMounted(loadTelemetry);
</script>

<template>
  <div class="so-auth-page">
    <div class="container-xl px-3 px-md-4 py-4 py-lg-5 flex-grow-1 d-flex flex-column justify-content-center">
      <!-- Minimal brand link blended into page background -->
      <div class="mb-3 mb-lg-4 d-flex align-items-center justify-content-between">
        <RouterLink to="/" class="so-auth-brand text-decoration-none">
          <img
            src="/icons/icon.svg"
            alt=""
            width="30"
            height="30"
            class="rounded-2"
          />
          <span>SummitOps</span>
        </RouterLink>
        <RouterLink to="/register" class="so-auth-top-link text-decoration-none">
          New trekker? <strong>Create account &rarr;</strong>
        </RouterLink>
      </div>

      <!-- Main Split-Screen Card Grid -->
      <div class="row g-4 align-items-stretch">
        <!-- Left Column: High-Contrast Sign-In Card -->
        <section class="col-lg-6 d-flex">
          <div class="so-signin-card w-100 d-flex flex-column justify-content-between">
            <div>
              <div class="mb-4">
                <span class="so-auth-badge mb-3">
                  <span class="material-symbols-outlined so-ico-xs">verified_user</span>
                  <span>MISSION CONTROL AUTH</span>
                </span>
                <h1 class="so-signin-title mb-1">Sign In to SummitOps</h1>
                <p class="so-signin-sub mb-0">
                  Select your operational role to access dispatch telemetry and field rosters.
                </p>
              </div>

              <!-- Interactive Role-Selector Tabs -->
              <div
                aria-label="Operational Role"
                class="so-role-tablist mb-4"
                role="tablist"
              >
                <button
                  v-for="tab in ROLE_TABS"
                  :key="tab.id"
                  type="button"
                  role="tab"
                  class="so-role-tab"
                  :class="{ 'is-active': selectedRole.id === tab.id }"
                  :aria-selected="selectedRole.id === tab.id ? 'true' : 'false'"
                  @click="selectRole(tab)"
                >
                  {{ tab.label }}
                </button>
              </div>

              <!-- Banners -->
              <div
                v-if="registeredNotice"
                class="so-feedback so-feedback-ok mb-3"
                role="status"
              >
                <span class="material-symbols-outlined so-ico-sm">check_circle</span>
                <span>Trekker account created successfully. Please sign in.</span>
              </div>

              <div
                v-if="errorMessage"
                class="so-feedback so-feedback-err mb-3"
                role="alert"
              >
                <span class="material-symbols-outlined so-ico-sm">error</span>
                <span>{{ errorMessage }}</span>
              </div>

              <!-- Sign-In Form -->
              <form novalidate class="d-flex flex-column gap-3" @submit.prevent="handleSubmit">
                <div>
                  <label class="so-field-label" for="login-identifier">
                    Username or Email <span class="text-danger" aria-hidden="true">*</span>
                  </label>
                  <div class="so-input-wrap">
                    <span class="material-symbols-outlined so-input-icon" aria-hidden="true">badge</span>
                    <input
                      id="login-identifier"
                      v-model="identifier"
                      name="username"
                      type="text"
                      class="so-input"
                      :class="{ 'is-invalid': fieldErrors.identifier }"
                      :placeholder="selectedRole.placeholder"
                      :aria-invalid="fieldErrors.identifier ? 'true' : 'false'"
                      :aria-describedby="fieldErrors.identifier ? 'login-identifier-error' : undefined"
                      autocomplete="username"
                      spellcheck="false"
                      autocorrect="off"
                      autocapitalize="none"
                      enterkeyhint="next"
                      required
                      @blur="validateIdentifier"
                      @input="fieldErrors.identifier = ''"
                    />
                  </div>
                  <div
                    v-if="fieldErrors.identifier"
                    id="login-identifier-error"
                    class="so-field-error"
                  >
                    {{ fieldErrors.identifier }}
                  </div>
                </div>

                <div>
                  <div class="d-flex align-items-center justify-content-between mb-1">
                    <label class="so-field-label mb-0" for="login-password">
                      Password <span class="text-danger" aria-hidden="true">*</span>
                    </label>
                    <span class="so-forgot-hint">Role-verified JWT</span>
                  </div>
                  <div class="so-input-wrap">
                    <span class="material-symbols-outlined so-input-icon" aria-hidden="true">lock</span>
                    <input
                      id="login-password"
                      v-model="password"
                      name="password"
                      :type="showPassword ? 'text' : 'password'"
                      class="so-input so-input-pw"
                      :class="{ 'is-invalid': fieldErrors.password }"
                      placeholder="Enter your password"
                      :aria-invalid="fieldErrors.password ? 'true' : 'false'"
                      :aria-describedby="fieldErrors.password ? 'login-password-error' : undefined"
                      autocomplete="current-password"
                      enterkeyhint="done"
                      required
                      @blur="validatePassword"
                      @input="fieldErrors.password = ''"
                    />
                    <button
                      type="button"
                      class="so-pw-toggle"
                      :aria-pressed="showPassword"
                      :aria-label="showPassword ? 'Hide password' : 'Show password'"
                      @click="showPassword = !showPassword"
                    >
                      <span class="material-symbols-outlined so-ico-md">
                        {{ showPassword ? "visibility_off" : "visibility" }}
                      </span>
                    </button>
                  </div>
                  <div
                    v-if="fieldErrors.password"
                    id="login-password-error"
                    class="so-field-error"
                  >
                    {{ fieldErrors.password }}
                  </div>
                </div>

                <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 py-1">
                  <label class="so-checkbox-label">
                    <input v-model="rememberWorkstation" type="checkbox" class="so-checkbox" />
                    <span>Remember this workstation</span>
                  </label>
                  <span class="so-role-chip">Role: {{ selectedRole.label }}</span>
                </div>

                <button
                  type="submit"
                  class="so-submit-btn"
                  :disabled="loading"
                >
                  <span>{{ loading ? "Signing In..." : "Sign In to Mission Control" }}</span>
                  <span class="material-symbols-outlined so-ico-md">arrow_forward</span>
                </button>
              </form>
            </div>

            <div class="so-signin-foot mt-4 pt-3">
              <span>Protected by zero-trust telemetry</span>
              <span class="so-fips-tag">FIPS 140-3</span>
            </div>
          </div>
        </section>

        <!-- Right Column: Atmospheric Alpine Operations Panel -->
        <aside class="col-lg-6 d-flex">
          <div class="so-telemetry-panel w-100 d-flex flex-column justify-content-between">
            <div class="so-telemetry-bg" aria-hidden="true"></div>
            <div class="so-topo-grid" aria-hidden="true"></div>
            <div class="so-telemetry-grad" aria-hidden="true"></div>

            <!-- Top Tactical Header -->
            <div class="position-relative p-4 d-flex flex-wrap align-items-center justify-content-between gap-2" style="z-index: 2">
              <div class="so-sector-pill">
                <span class="so-sector-dot"></span>
                <span>SECTOR 04 &middot; CASCADE RANGE</span>
              </div>
              <span class="so-elev-tag">ELEV 3,420M &middot; 47.6062&deg; N</span>
            </div>

            <!-- Bottom Tactical Telemetry Card -->
            <div class="position-relative p-4 d-flex flex-column gap-3" style="z-index: 2">
              <div>
                <h2 class="so-telemetry-title mb-1">Global Expedition Telemetry</h2>
                <p class="so-telemetry-desc mb-0">
                  Real-time satellite burst routing and encrypted field-team coordination across remote alpine corridors.
                </p>
              </div>

              <div class="row g-3">
                <div class="col-sm-6">
                  <div class="so-stat-tile so-tile-orange">
                    <div class="so-tile-label">OPEN EXPEDITIONS</div>
                    <div class="so-tile-val">{{ liveStats.open_treks }}</div>
                    <div class="so-tile-sub so-tile-mint">{{ liveStats.total_treks }} total routes tracked</div>
                  </div>
                </div>
                <div class="col-sm-6">
                  <div class="so-stat-tile so-tile-mint-border">
                    <div class="so-tile-label">ACTIVE TREKKERS</div>
                    <div class="so-tile-val">{{ liveStats.total_trekkers }}</div>
                    <div class="so-tile-sub">Registered field participants</div>
                  </div>
                </div>
              </div>

              <div class="so-readiness-strip">
                <span class="so-readiness-spacer" aria-hidden="true">&nbsp;</span>
                <span class="d-inline-flex align-items-center gap-2">
                  <span class="material-symbols-outlined so-ico-md" style="color: #fd6c1a">speed</span>
                  <span>99.98% Uptime</span>
                </span>
                <span class="d-inline-flex align-items-center gap-2">
                  <span class="material-symbols-outlined so-ico-md" style="color: #c1ecd4">enhanced_encryption</span>
                  <span>AES-256 Encrypted</span>
                </span>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </div>

    <!-- Subtle Compact Footer -->
    <footer class="so-auth-footer">
      <div class="container-xl px-3 px-md-4 py-3 d-flex flex-column flex-md-row align-items-center justify-content-between gap-2">
        <span>&copy; 2026 SummitOps. All rights reserved.</span>
        <div class="d-flex flex-wrap justify-content-center gap-3">
          <RouterLink to="/">Overview</RouterLink>
          <RouterLink to="/register">Register</RouterLink>
          <a href="#login-identifier">Privacy Policy</a>
          <a href="#login-identifier">Terms of Service</a>
        </div>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.so-auth-page {
  min-height: 100vh;
  background: var(--so-surface);
  color: var(--so-on-surface);
  font-family: var(--so-font-body);
  display: flex;
  flex-direction: column;
}

.so-ico-xs {
  font-size: 0.9rem;
}
.so-ico-sm {
  font-size: 1.05rem;
}
.so-ico-md {
  font-size: 1.15rem;
}

.so-auth-brand {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: 1.2rem;
  letter-spacing: -0.02em;
  color: var(--so-primary);
}

.so-auth-top-link {
  font-size: 0.84rem;
  color: var(--so-on-surface-variant);
}

.so-auth-top-link strong {
  color: var(--so-primary);
}

.so-auth-top-link:hover strong {
  color: var(--so-secondary);
}

/* Sign-In Card */
.so-signin-card {
  background: var(--so-surface-lowest);
  border: 1px solid var(--so-outline-variant);
  border-radius: 0.85rem;
  padding: clamp(1.5rem, 3vw, 2.25rem);
  box-shadow: 0 2px 10px rgba(11, 28, 48, 0.05);
}

.so-auth-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.28rem 0.65rem;
  border-radius: 0.45rem;
  background: var(--so-primary-fixed);
  color: var(--so-primary-container);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.06em;
}

.so-signin-title {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: 1.55rem;
  color: var(--so-primary);
  letter-spacing: -0.015em;
}

.so-signin-sub {
  font-size: 0.88rem;
  color: var(--so-on-surface-variant);
}

/* Role Tabs */
.so-role-tablist {
  background: var(--so-surface-low);
  padding: 0.28rem;
  border-radius: 0.55rem;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.25rem;
}

.so-role-tab {
  border: 0;
  background: transparent;
  color: var(--so-on-surface-variant);
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0.55rem 0.5rem;
  border-radius: 0.4rem;
  transition: all 0.16s ease;
  cursor: pointer;
}

.so-role-tab:hover {
  color: var(--so-primary);
}

.so-role-tab.is-active {
  background: var(--so-surface-lowest);
  color: var(--so-primary);
  font-weight: 700;
  box-shadow: 0 1px 4px rgba(11, 28, 48, 0.08);
}

/* Feedback */
.so-feedback {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.65rem 0.85rem;
  border-radius: 0.5rem;
  font-size: 0.8rem;
  font-weight: 500;
}

.so-feedback-ok {
  background: var(--so-primary-fixed);
  color: #002114;
}

.so-feedback-err {
  background: #ffdad6;
  color: #93000a;
}

/* Inputs */
.so-field-label {
  display: block;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--so-on-surface);
  margin-bottom: 0.35rem;
}

.so-forgot-hint {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--so-primary-container);
}

.so-input-wrap {
  position: relative;
}

.so-input-icon {
  position: absolute;
  left: 0.75rem;
  top: 50%;
  transform: translateY(-50%);
  color: var(--so-outline);
  font-size: 1.1rem;
  pointer-events: none;
}

.so-input {
  width: 100%;
  height: 2.65rem;
  padding: 0 0.85rem 0 2.4rem;
  border-radius: 0.5rem;
  border: 1px solid var(--so-outline-variant);
  background: var(--so-surface-lowest);
  color: var(--so-on-surface);
  font-size: 0.88rem;
  transition: border-color 0.16s ease, box-shadow 0.16s ease;
}

.so-input-pw {
  padding-right: 2.5rem;
}

.so-input:focus {
  outline: none;
  border-color: var(--so-primary-container);
  box-shadow: 0 0 0 3px var(--so-primary-fixed);
}

.so-input.is-invalid {
  border-color: var(--so-error);
}

.so-pw-toggle {
  position: absolute;
  right: 0.45rem;
  top: 50%;
  transform: translateY(-50%);
  border: 0;
  background: transparent;
  color: var(--so-on-surface-variant);
  padding: 0.3rem;
  border-radius: 0.35rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.so-pw-toggle:hover {
  color: var(--so-primary);
}

.so-field-error {
  margin-top: 0.25rem;
  font-size: 0.74rem;
  color: var(--so-error);
}

.so-checkbox-label {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.82rem;
  color: var(--so-on-surface-variant);
  cursor: pointer;
  user-select: none;
}

.so-checkbox {
  width: 1rem;
  height: 1rem;
  accent-color: var(--so-primary-container);
}

.so-role-chip {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: var(--so-on-surface-variant);
  background: var(--so-surface-low);
  padding: 0.25rem 0.55rem;
  border-radius: 0.3rem;
}

/* Submit Button */
.so-submit-btn {
  width: 100%;
  height: 2.85rem;
  border: 0;
  border-radius: 0.5rem;
  background: var(--so-primary-container);
  color: #ffffff;
  font-size: 0.9rem;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  box-shadow: 0 2px 8px rgba(1, 45, 29, 0.16);
  transition: background-color 0.16s ease, transform 0.1s ease;
  cursor: pointer;
}

.so-submit-btn:hover:not(:disabled) {
  background: var(--so-primary);
}

.so-submit-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.so-signin-foot {
  border-top: 1px solid var(--so-outline-variant);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.74rem;
  color: var(--so-on-surface-variant);
}

.so-fips-tag {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--so-primary-container);
}

/* Right Telemetry Panel */
.so-telemetry-panel {
  position: relative;
  border-radius: 0.85rem;
  border: 1px solid var(--so-outline-variant);
  overflow: hidden;
  min-height: 540px;
  background: #19273a;
  color: #ffffff;
}

.so-telemetry-bg {
  position: absolute;
  inset: 0;
  background-image: url("https://lh3.googleusercontent.com/aida-public/AB6AXuDDRRU1zbb1XrCwHtIA5dTsn0Sh8hviWIL_aSoQQ0MQ6ct36Ghaiiqd9KYRdq1JniJ7rNZHak_q-WowP9pMTxh9F5W8Z2rPFFugvdmsAzOx5LxrdHYxHKBE0C-mDr2Wb3zRtDklMcGxvsKyLNRqemlYqT3V7E1How8ukti0okrVW4kKkRCnwk3mXZrIzbQoDUJJjypI9P4-kkpPaQZ1LzpdSqgjBGmkpQ1De7ncmfo");
  background-size: cover;
  background-position: center;
  opacity: 0.35;
}

.so-topo-grid {
  position: absolute;
  inset: 0;
  background-image:
    radial-gradient(circle at 20% 25%, rgba(165, 208, 185, 0.14) 0%, transparent 45%),
    radial-gradient(circle at 80% 75%, rgba(253, 108, 26, 0.12) 0%, transparent 40%),
    repeating-radial-gradient(circle at 70% 30%, transparent 0, transparent 22px, rgba(165, 208, 185, 0.08) 23px, transparent 24px);
}

.so-telemetry-grad {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(25, 39, 58, 0.1) 0%, rgba(25, 39, 58, 0.72) 55%, rgba(25, 39, 58, 0.96) 100%);
}

.so-sector-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  background: rgba(47, 61, 81, 0.9);
  border: 1px solid rgba(113, 121, 115, 0.4);
  padding: 0.38rem 0.75rem;
  border-radius: 0.45rem;
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #ffffff;
}

.so-sector-dot {
  width: 0.48rem;
  height: 0.48rem;
  border-radius: 999px;
  background: var(--so-secondary-container);
  animation: so-pulse 1.8s ease-in-out infinite;
}

.so-elev-tag {
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #99a8bf;
}

.so-telemetry-title {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: 1.3rem;
  color: #ffffff;
}

.so-telemetry-desc {
  font-size: 0.86rem;
  color: #99a8bf;
}

.so-stat-tile {
  background: rgba(47, 61, 81, 0.9);
  border: 1px solid rgba(113, 121, 115, 0.4);
  border-radius: 0.55rem;
  padding: 1rem;
}

.so-tile-orange {
  border-left: 3px solid var(--so-secondary-container);
}

.so-tile-mint-border {
  border-left: 3px solid var(--so-primary-fixed);
}

.so-tile-label {
  font-size: 0.66rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: #99a8bf;
}

.so-tile-val {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: 2rem;
  line-height: 1.15;
  color: #ffffff;
  margin-top: 0.2rem;
}

.so-tile-sub {
  font-size: 0.74rem;
  color: #99a8bf;
  margin-top: 0.15rem;
}

.so-tile-mint {
  color: var(--so-primary-fixed);
}

.so-readiness-strip {
  background: rgba(47, 61, 81, 0.95);
  border: 1px solid rgba(113, 121, 115, 0.4);
  border-radius: 0.55rem;
  padding: 0.85rem 1rem;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.76rem;
  font-weight: 600;
  color: #ffffff;
}

.so-readiness-spacer {
  display: inline-flex;
  align-items: center;
  min-width: 9.5rem;
}

/* Footer */
.so-auth-footer {
  background: var(--so-surface-low);
  border-top: 1px solid var(--so-outline-variant);
  font-size: 0.75rem;
  color: var(--so-on-surface-variant);
}

.so-auth-footer a {
  color: var(--so-on-surface-variant);
  text-decoration: none;
  font-weight: 600;
}

.so-auth-footer a:hover {
  color: var(--so-primary);
}
</style>
