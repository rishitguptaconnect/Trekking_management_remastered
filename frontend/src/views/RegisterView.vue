<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import auth from "../store/auth";
import toast from "../store/toast";

const router = useRouter();

const form = reactive({
  full_name: "",
  username: "",
  email: "",
  contact: "",
  password: "",
  confirm_password: "",
});

const fieldErrors = reactive({
  full_name: "",
  username: "",
  email: "",
  contact: "",
  password: "",
  confirm_password: "",
});

const showPassword = ref(false);
const loading = ref(false);
const errorMessage = ref("");

function isValidEmail(val) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val);
}

function validateField(name) {
  if (name === "full_name") {
    fieldErrors.full_name = form.full_name.trim()
      ? ""
      : "Full name is required.";
  } else if (name === "username") {
    const u = form.username.trim();
    fieldErrors.username = !u
      ? "Username is required."
      : u.length < 3
        ? "Username must be at least 3 characters."
        : "";
  } else if (name === "email") {
    const e = form.email.trim();
    fieldErrors.email = !e
      ? "Email address is required."
      : !isValidEmail(e)
        ? "Enter a valid email address (e.g. you@example.com)."
        : "";
  } else if (name === "contact") {
    const c = form.contact.trim();
    fieldErrors.contact =
      c && !/^[0-9+\-\s()]{7,20}$/.test(c)
        ? "Enter a valid phone number (7–20 digits)."
        : "";
  } else if (name === "password") {
    fieldErrors.password = !form.password
      ? "Password is required."
      : form.password.length < 6
        ? "Password must be at least 6 characters long."
        : "";
    if (form.confirm_password) {
      fieldErrors.confirm_password =
        form.password === form.confirm_password
          ? ""
          : "Passwords do not match.";
    }
  } else if (name === "confirm_password") {
    fieldErrors.confirm_password = !form.confirm_password
      ? "Please confirm your password."
      : form.password !== form.confirm_password
        ? "Passwords do not match."
        : "";
  }
  return !fieldErrors[name];
}

function validateAll() {
  const keys = [
    "full_name",
    "username",
    "email",
    "contact",
    "password",
    "confirm_password",
  ];
  let firstBad = null;
  for (const key of keys) {
    if (!validateField(key) && !firstBad) {
      firstBad = key;
    }
  }
  return firstBad;
}

const fieldDomIds = {
  full_name: "reg-fullname",
  username: "reg-username",
  email: "reg-email",
  contact: "reg-contact",
  password: "reg-password",
  confirm_password: "reg-confirm-password",
};

async function handleSubmit() {
  errorMessage.value = "";
  const firstInvalid = validateAll();
  if (firstInvalid) {
    document.getElementById(fieldDomIds[firstInvalid])?.focus();
    return;
  }

  loading.value = true;
  try {
    await auth.register({
      full_name: form.full_name.trim(),
      username: form.username.trim(),
      email: form.email.trim(),
      contact: form.contact.trim(),
      password: form.password,
      confirm_password: form.confirm_password,
    });
    toast.success("Trekker account created! Please sign in.");
    router.push({ path: "/login", query: { registered: "1" } });
  } catch (err) {
    const serverFields = err.data?.field_errors || {};
    for (const [k, v] of Object.entries(serverFields)) {
      if (k in fieldErrors) fieldErrors[k] = v;
    }
    errorMessage.value = err.message || "Registration failed.";
    toast.error(errorMessage.value);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="so-reg-page">
    <div class="container-xl px-3 px-md-4 py-4 py-lg-5 flex-grow-1 d-flex flex-column justify-content-center">
      <!-- Minimal top row -->
      <div class="mb-3 mb-lg-4 d-flex align-items-center justify-content-between">
        <RouterLink to="/" class="so-reg-brand text-decoration-none">
          <img
            src="/icons/icon.svg"
            alt=""
            width="30"
            height="30"
            class="rounded-2"
          />
          <span>SummitOps</span>
        </RouterLink>
        <RouterLink to="/login" class="so-reg-top-link text-decoration-none">
          Already registered? <strong>Sign In &rarr;</strong>
        </RouterLink>
      </div>

      <div class="row g-4 align-items-stretch">
        <!-- Left: Registration Form Card -->
        <section class="col-lg-7 d-flex">
          <div class="so-reg-card w-100 d-flex flex-column justify-content-between">
            <div>
              <div class="mb-4">
                <span class="so-reg-badge mb-3">
                  <span class="so-reg-dot"></span>
                  <span>MISSION CONTROL ONBOARDING</span>
                </span>
                <h1 class="so-reg-title mb-1">Create SummitOps Account</h1>
                <p class="so-reg-sub mb-0">
                  Self-registration is exclusively for <strong>Trekkers</strong>.
                  Trek Staff accounts are provisioned by the Administrator.
                </p>
              </div>

              <div v-if="errorMessage" class="so-reg-err mb-3" role="alert">
                <span class="material-symbols-outlined" style="font-size: 1.05rem">error</span>
                <span>{{ errorMessage }}</span>
              </div>

              <form novalidate class="row g-3" @submit.prevent="handleSubmit">
                <div class="col-md-6">
                  <label for="reg-fullname" class="so-label">
                    Full Name <span class="text-danger" aria-hidden="true">*</span>
                  </label>
                  <div class="so-input-group-icon">
                    <span class="material-symbols-outlined">person</span>
                    <input
                      id="reg-fullname"
                      v-model="form.full_name"
                      name="full-name"
                      type="text"
                      class="so-input"
                      :class="{ 'is-invalid': fieldErrors.full_name }"
                      :aria-invalid="fieldErrors.full_name ? 'true' : 'false'"
                      :aria-describedby="fieldErrors.full_name ? 'reg-fullname-error' : undefined"
                      placeholder="Elena Vance"
                      autocomplete="name"
                      enterkeyhint="next"
                      required
                      @blur="validateField('full_name')"
                      @input="fieldErrors.full_name = ''"
                    />
                  </div>
                  <div
                    v-if="fieldErrors.full_name"
                    id="reg-fullname-error"
                    class="so-field-error"
                  >
                    {{ fieldErrors.full_name }}
                  </div>
                </div>

                <div class="col-md-6">
                  <label for="reg-username" class="so-label">
                    Username <span class="text-danger" aria-hidden="true">*</span>
                  </label>
                  <div class="so-input-group-icon">
                    <span class="material-symbols-outlined">alternate_email</span>
                    <input
                      id="reg-username"
                      v-model="form.username"
                      name="username"
                      type="text"
                      minlength="3"
                      class="so-input"
                      :class="{ 'is-invalid': fieldErrors.username }"
                      :aria-invalid="fieldErrors.username ? 'true' : 'false'"
                      :aria-describedby="fieldErrors.username ? 'reg-username-error' : undefined"
                      placeholder="elena_vance"
                      autocomplete="username"
                      spellcheck="false"
                      autocorrect="off"
                      autocapitalize="none"
                      enterkeyhint="next"
                      required
                      @blur="validateField('username')"
                      @input="fieldErrors.username = ''"
                    />
                  </div>
                  <div
                    v-if="fieldErrors.username"
                    id="reg-username-error"
                    class="so-field-error"
                  >
                    {{ fieldErrors.username }}
                  </div>
                </div>

                <div class="col-md-6">
                  <label for="reg-email" class="so-label">
                    Email Address <span class="text-danger" aria-hidden="true">*</span>
                  </label>
                  <div class="so-input-group-icon">
                    <span class="material-symbols-outlined">mail</span>
                    <input
                      id="reg-email"
                      v-model="form.email"
                      name="email"
                      type="email"
                      inputmode="email"
                      class="so-input"
                      :class="{ 'is-invalid': fieldErrors.email }"
                      :aria-invalid="fieldErrors.email ? 'true' : 'false'"
                      :aria-describedby="fieldErrors.email ? 'reg-email-error' : undefined"
                      placeholder="elena@example.com"
                      autocomplete="email"
                      spellcheck="false"
                      enterkeyhint="next"
                      required
                      @blur="validateField('email')"
                      @input="fieldErrors.email = ''"
                    />
                  </div>
                  <div
                    v-if="fieldErrors.email"
                    id="reg-email-error"
                    class="so-field-error"
                  >
                    {{ fieldErrors.email }}
                  </div>
                </div>

                <div class="col-md-6">
                  <label for="reg-contact" class="so-label">
                    Contact Number <span class="text-muted fw-normal">(optional)</span>
                  </label>
                  <div class="so-input-group-icon">
                    <span class="material-symbols-outlined">call</span>
                    <input
                      id="reg-contact"
                      v-model="form.contact"
                      name="tel"
                      type="tel"
                      class="so-input"
                      :class="{ 'is-invalid': fieldErrors.contact }"
                      :aria-invalid="fieldErrors.contact ? 'true' : 'false'"
                      :aria-describedby="fieldErrors.contact ? 'reg-contact-error' : undefined"
                      placeholder="+91 98765 43210"
                      autocomplete="tel"
                      enterkeyhint="next"
                      @blur="validateField('contact')"
                      @input="fieldErrors.contact = ''"
                    />
                  </div>
                  <div
                    v-if="fieldErrors.contact"
                    id="reg-contact-error"
                    class="so-field-error"
                  >
                    {{ fieldErrors.contact }}
                  </div>
                </div>

                <div class="col-md-6">
                  <label for="reg-password" class="so-label">
                    Password <span class="text-muted fw-normal">(min. 6 chars)</span>
                    <span class="text-danger" aria-hidden="true">*</span>
                  </label>
                  <div class="so-input-group-icon">
                    <span class="material-symbols-outlined">lock</span>
                    <input
                      id="reg-password"
                      v-model="form.password"
                      name="new-password"
                      :type="showPassword ? 'text' : 'password'"
                      class="so-input"
                      style="padding-right: 2.5rem"
                      :class="{ 'is-invalid': fieldErrors.password }"
                      :aria-invalid="fieldErrors.password ? 'true' : 'false'"
                      :aria-describedby="fieldErrors.password ? 'reg-password-error' : undefined"
                      placeholder="Create a password"
                      autocomplete="new-password"
                      minlength="6"
                      enterkeyhint="next"
                      required
                      @blur="validateField('password')"
                      @input="fieldErrors.password = ''"
                    />
                    <button
                      type="button"
                      class="so-pw-eye"
                      :aria-pressed="showPassword"
                      :aria-label="showPassword ? 'Hide passwords' : 'Show passwords'"
                      @click="showPassword = !showPassword"
                    >
                      <span class="material-symbols-outlined" style="font-size: 1.1rem">
                        {{ showPassword ? "visibility_off" : "visibility" }}
                      </span>
                    </button>
                  </div>
                  <div
                    v-if="fieldErrors.password"
                    id="reg-password-error"
                    class="so-field-error"
                  >
                    {{ fieldErrors.password }}
                  </div>
                </div>

                <div class="col-md-6">
                  <label for="reg-confirm-password" class="so-label">
                    Confirm Password <span class="text-danger" aria-hidden="true">*</span>
                  </label>
                  <div class="so-input-group-icon">
                    <span class="material-symbols-outlined">lock_reset</span>
                    <input
                      id="reg-confirm-password"
                      v-model="form.confirm_password"
                      name="confirm-password"
                      :type="showPassword ? 'text' : 'password'"
                      class="so-input"
                      :class="{ 'is-invalid': fieldErrors.confirm_password }"
                      :aria-invalid="fieldErrors.confirm_password ? 'true' : 'false'"
                      :aria-describedby="
                        fieldErrors.confirm_password ? 'reg-confirm-error' : undefined
                      "
                      placeholder="Re-enter password"
                      autocomplete="new-password"
                      minlength="6"
                      enterkeyhint="done"
                      required
                      @blur="validateField('confirm_password')"
                      @input="fieldErrors.confirm_password = ''"
                    />
                  </div>
                  <div
                    v-if="fieldErrors.confirm_password"
                    id="reg-confirm-error"
                    class="so-field-error"
                  >
                    {{ fieldErrors.confirm_password }}
                  </div>
                </div>

                <div class="col-12 pt-1">
                  <button
                    type="submit"
                    class="so-reg-submit w-100"
                    :disabled="loading"
                  >
                    <span>{{ loading ? "Creating Account..." : "Create Trekker Account" }}</span>
                    <span class="material-symbols-outlined" style="font-size: 1.15rem">arrow_forward</span>
                  </button>
                </div>
              </form>
            </div>

            <div class="so-reg-foot mt-4 pt-3">
              <span>Already have a trekker or staff account?</span>
              <RouterLink to="/login" class="so-reg-link">
                Sign In
                <span class="material-symbols-outlined" style="font-size: 1rem">login</span>
              </RouterLink>
            </div>
          </div>
        </section>

        <!-- Right: Atmospheric Alpine Dispatch Panel -->
        <aside class="col-lg-5 d-flex">
          <div class="so-reg-aside w-100 d-flex flex-column justify-content-between">
            <div class="so-reg-aside-bg" aria-hidden="true"></div>
            <div class="so-reg-aside-grad" aria-hidden="true"></div>

            <div class="position-relative p-4 d-flex flex-wrap align-items-center justify-content-between gap-2" style="z-index: 2">
              <span class="so-reg-sector">
                <span class="so-reg-sector-dot"></span>
                GLOBAL EXPEDITION NETWORK
              </span>
              <span style="font-size: 0.68rem; font-weight: 700; letter-spacing: 0.06em; color: #99a8bf">
                SECTOR 04 // ALPINE
              </span>
            </div>

            <div class="position-relative p-4" style="z-index: 2">
              <h2 class="so-reg-aside-title mb-2">
                Command-grade dispatch for extreme terrain.
              </h2>
              <p class="so-reg-aside-desc mb-4">
                Reserve verified slots atomically, track upcoming mountain departures,
                receive automated reminders, and export your full booking history.
              </p>

              <div class="row g-2 mb-3">
                <div class="col-4">
                  <div class="so-reg-stat">
                    <div class="so-reg-stat-num">450+</div>
                    <div class="so-reg-stat-lbl">Partner Agencies</div>
                  </div>
                </div>
                <div class="col-4">
                  <div class="so-reg-stat">
                    <div class="so-reg-stat-num">99.98%</div>
                    <div class="so-reg-stat-lbl">Uptime</div>
                  </div>
                </div>
                <div class="col-4">
                  <div class="so-reg-stat">
                    <div class="so-reg-stat-num">AES-256</div>
                    <div class="so-reg-stat-lbl">Encrypted</div>
                  </div>
                </div>
              </div>

              <div class="so-reg-ready">
                <div class="d-flex align-items-center gap-2">
                  <span class="material-symbols-outlined" style="color: #fd6c1a; font-size: 1.35rem">satellite_alt</span>
                  <div>
                    <div class="fw-bold" style="font-size: 0.78rem; color: #ffffff">
                      Iridium &amp; Garmin inReach Ready
                    </div>
                    <div style="font-size: 0.68rem; color: #99a8bf">
                      Automated trek reminders &amp; instant CSV exports
                    </div>
                  </div>
                </div>
                <span style="font-size: 0.65rem; font-weight: 700; color: #c1ecd4; letter-spacing: 0.06em">
                  ACTIVE
                </span>
              </div>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </div>
</template>

<style scoped>
.so-reg-page {
  min-height: 100vh;
  background: var(--so-surface);
  color: var(--so-on-surface);
  display: flex;
  flex-direction: column;
}

.so-reg-brand {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: 1.2rem;
  letter-spacing: -0.02em;
  color: var(--so-primary);
}

.so-reg-top-link {
  font-size: 0.84rem;
  color: var(--so-on-surface-variant);
}

.so-reg-top-link strong {
  color: var(--so-primary);
}

.so-reg-card {
  background: var(--so-surface-lowest);
  border: 1px solid var(--so-outline-variant);
  border-radius: 0.85rem;
  padding: clamp(1.5rem, 3vw, 2.25rem);
  box-shadow: 0 2px 10px rgba(11, 28, 48, 0.05);
}

.so-reg-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.28rem 0.65rem;
  border-radius: 0.45rem;
  background: var(--so-primary-fixed);
  color: var(--so-primary-container);
  font-size: 0.66rem;
  font-weight: 700;
  letter-spacing: 0.07em;
}

.so-reg-dot {
  width: 0.45rem;
  height: 0.45rem;
  border-radius: 999px;
  background: var(--so-primary-container);
}

.so-reg-title {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: 1.65rem;
  color: var(--so-primary);
  letter-spacing: -0.02em;
}

.so-reg-sub {
  font-size: 0.86rem;
  color: var(--so-on-surface-variant);
}

.so-reg-err {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.65rem 0.85rem;
  border-radius: 0.5rem;
  background: var(--so-error-bg);
  color: var(--so-error-text);
  font-size: 0.8rem;
  font-weight: 500;
}

.so-pw-eye {
  position: absolute;
  right: 0.4rem;
  top: 50%;
  transform: translateY(-50%);
  border: 0;
  background: transparent;
  color: var(--so-on-surface-variant);
  padding: 0.25rem;
  border-radius: 0.35rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.so-pw-eye:hover {
  color: var(--so-primary);
}

.so-reg-submit {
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
  transition: background-color 0.15s ease;
  cursor: pointer;
}

.so-reg-submit:hover:not(:disabled) {
  background: var(--so-primary);
}

.so-reg-submit:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.so-reg-foot {
  border-top: 1px solid var(--so-surface-container);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.82rem;
  color: var(--so-on-surface-variant);
}

.so-reg-link {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  font-weight: 700;
  color: var(--so-primary);
  text-decoration: none;
}

.so-reg-link:hover {
  color: var(--so-secondary);
}

.so-reg-aside {
  position: relative;
  border-radius: 0.85rem;
  overflow: hidden;
  min-height: 520px;
  background: #19273a;
  color: #ffffff;
}

.so-reg-aside-bg {
  position: absolute;
  inset: 0;
  background-image: url("https://lh3.googleusercontent.com/aida-public/AB6AXuDDRRU1zbb1XrCwHtIA5dTsn0Sh8hviWIL_aSoQQ0MQ6ct36Ghaiiqd9KYRdq1JniJ7rNZHak_q-WowP9pMTxh9F5W8Z2rPFFugvdmsAzOx5LxrdHYxHKBE0C-mDr2Wb3zRtDklMcGxvsKyLNRqemlYqT3V7E1How8ukti0okrVW4kKkRCnwk3mXZrIzbQoDUJJjypI9P4-kkpPaQZ1LzpdSqgjBGmkpQ1De7ncmfo");
  background-size: cover;
  background-position: center;
  opacity: 0.35;
}

.so-reg-aside-grad {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(25, 39, 58, 0.15) 0%, rgba(25, 39, 58, 0.72) 55%, rgba(25, 39, 58, 0.96) 100%);
}

.so-reg-sector {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  background: rgba(47, 61, 81, 0.9);
  border: 1px solid rgba(113, 121, 115, 0.4);
  padding: 0.35rem 0.7rem;
  border-radius: 0.45rem;
  font-size: 0.65rem;
  font-weight: 700;
  letter-spacing: 0.06em;
}

.so-reg-sector-dot {
  width: 0.46rem;
  height: 0.46rem;
  border-radius: 999px;
  background: var(--so-secondary-container);
}

.so-reg-aside-title {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: 1.55rem;
  line-height: 1.25;
  color: #ffffff;
}

.so-reg-aside-desc {
  font-size: 0.85rem;
  color: #b9c7e0;
}

.so-reg-stat {
  background: rgba(47, 61, 81, 0.85);
  border: 1px solid rgba(113, 121, 115, 0.35);
  border-radius: 0.5rem;
  padding: 0.7rem 0.6rem;
}

.so-reg-stat-num {
  font-family: var(--so-font-display);
  font-weight: 700;
  font-size: 1.05rem;
  color: #ffffff;
}

.so-reg-stat-lbl {
  font-size: 0.66rem;
  color: #99a8bf;
}

.so-reg-ready {
  background: rgba(47, 61, 81, 0.92);
  border: 1px solid rgba(113, 121, 115, 0.35);
  border-left: 3px solid var(--so-secondary-container);
  border-radius: 0.55rem;
  padding: 0.85rem 1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}
</style>
