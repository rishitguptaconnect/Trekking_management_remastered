<script setup>
import { onMounted, reactive, ref } from "vue";
import api from "../../services/api";
import auth from "../../store/auth";
import toast from "../../store/toast";

const loading = ref(true);
const saving = ref(false);
const showPassword = ref(false);
const errorMessage = ref("");
const successMessage = ref("");
const username = ref("");

const form = reactive({
  full_name: "",
  email: "",
  contact: "",
  new_password: "",
  confirm_password: "",
});

const fieldErrors = reactive({
  full_name: "",
  email: "",
  contact: "",
  new_password: "",
  confirm_password: "",
});

function isValidEmail(val) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val);
}

function validateField(name) {
  if (name === "full_name") {
    fieldErrors.full_name = form.full_name.trim()
      ? ""
      : "Full name is required.";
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
  } else if (name === "new_password") {
    if (!form.new_password && !form.confirm_password) {
      fieldErrors.new_password = "";
    } else if (form.new_password.length < 6) {
      fieldErrors.new_password =
        "New password must be at least 6 characters long.";
    } else {
      fieldErrors.new_password = "";
    }
    if (form.confirm_password) {
      fieldErrors.confirm_password =
        form.new_password === form.confirm_password
          ? ""
          : "New password and confirm password do not match.";
    }
  } else if (name === "confirm_password") {
    if (!form.new_password && !form.confirm_password) {
      fieldErrors.confirm_password = "";
    } else if (form.new_password !== form.confirm_password) {
      fieldErrors.confirm_password =
        "New password and confirm password do not match.";
    } else {
      fieldErrors.confirm_password = "";
    }
  }
  return !fieldErrors[name];
}

function validateAll() {
  const keys = [
    "full_name",
    "email",
    "contact",
    "new_password",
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

const domIds = {
  full_name: "profile-fullname",
  email: "profile-email",
  contact: "profile-contact",
  new_password: "profile-new-password",
  confirm_password: "profile-confirm-password",
};

async function fetchProfile() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const profile = await api.get("/user/profile");
    username.value = profile.username || "";
    form.full_name = profile.full_name || "";
    form.email = profile.email || "";
    form.contact = profile.contact || "";
    form.new_password = "";
    form.confirm_password = "";
  } catch (err) {
    errorMessage.value = err.message || "Failed to load profile.";
  } finally {
    loading.value = false;
  }
}

async function handleSave() {
  errorMessage.value = "";
  successMessage.value = "";

  const firstBad = validateAll();
  if (firstBad) {
    document.getElementById(domIds[firstBad])?.focus();
    return;
  }

  saving.value = true;
  try {
    const payload = {
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      contact: form.contact.trim(),
    };
    if (form.new_password) {
      payload.new_password = form.new_password;
      payload.confirm_password = form.confirm_password;
    }

    const res = await api.put("/user/profile", payload);
    const updatedUser = res.user || res;
    if (auth.token) {
      auth.setSession(auth.token, updatedUser);
    }
    form.new_password = "";
    form.confirm_password = "";
    successMessage.value = res.message || "Profile updated successfully.";
    toast.success(successMessage.value);
  } catch (err) {
    const serverFields = err.data?.field_errors || {};
    for (const [k, v] of Object.entries(serverFields)) {
      if (k in fieldErrors) fieldErrors[k] = v;
    }
    errorMessage.value = err.message || "Failed to update profile.";
    toast.error(errorMessage.value);
  } finally {
    saving.value = false;
  }
}

onMounted(fetchProfile);
</script>

<template>
  <div>
    <!-- Header -->
    <div class="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
      <div>
        <span class="so-eyebrow-sm">Account &amp; Security</span>
        <h1 class="so-page-title">Profile &amp; Account Security</h1>
        <p class="so-page-sub">
          Update your contact details or rotate your account password
        </p>
      </div>
      <button
        type="submit"
        form="profile-form"
        class="so-btn-primary"
        :disabled="saving || loading"
      >
        <span class="material-symbols-outlined" style="font-size: 1.05rem">save</span>
        {{ saving ? "Saving..." : "Save Changes" }}
      </button>
    </div>

    <div v-if="successMessage" class="alert alert-success py-2" role="status">
      {{ successMessage }}
    </div>
    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <div v-if="loading" class="so-card p-5 text-center text-muted">
      Loading profile...
    </div>

    <form v-else id="profile-form" novalidate class="row g-4" @submit.prevent="handleSave">
      <!-- Left: Personal Information -->
      <div class="col-lg-7">
        <div class="so-card h-100">
          <div class="so-card-header">
            <h2 class="so-card-title d-inline-flex align-items-center gap-2">
              <span class="material-symbols-outlined" style="color: #1b4332; font-size: 1.15rem">person</span>
              Trekker Identity
            </h2>
            <span class="so-badge so-badge-mint">Manifest Synced</span>
          </div>

          <div class="p-4 row g-3">
            <div class="col-12">
              <label for="profile-username" class="so-label">Username</label>
              <input
                id="profile-username"
                :value="username"
                type="text"
                class="so-input"
                readonly
                disabled
              />
              <div class="form-text small">Your username is permanent and unique.</div>
            </div>

            <div class="col-12">
              <label for="profile-fullname" class="so-label">
                Full Name <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="profile-fullname"
                v-model="form.full_name"
                name="full_name"
                type="text"
                class="so-input"
                :class="{ 'is-invalid': fieldErrors.full_name }"
                :aria-invalid="fieldErrors.full_name ? 'true' : 'false'"
                :aria-describedby="fieldErrors.full_name ? 'profile-fullname-error' : undefined"
                autocomplete="name"
                required
                @blur="validateField('full_name')"
                @input="fieldErrors.full_name = ''"
              />
              <div v-if="fieldErrors.full_name" id="profile-fullname-error" class="so-field-error">
                {{ fieldErrors.full_name }}
              </div>
            </div>

            <div class="col-md-6">
              <label for="profile-email" class="so-label">
                Email Address <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="profile-email"
                v-model="form.email"
                name="email"
                type="email"
                inputmode="email"
                class="so-input"
                :class="{ 'is-invalid': fieldErrors.email }"
                :aria-invalid="fieldErrors.email ? 'true' : 'false'"
                :aria-describedby="fieldErrors.email ? 'profile-email-error' : undefined"
                autocomplete="email"
                spellcheck="false"
                required
                @blur="validateField('email')"
                @input="fieldErrors.email = ''"
              />
              <div v-if="fieldErrors.email" id="profile-email-error" class="so-field-error">
                {{ fieldErrors.email }}
              </div>
            </div>

            <div class="col-md-6">
              <label for="profile-contact" class="so-label">
                Contact Number <span class="text-muted fw-normal">(optional)</span>
              </label>
              <input
                id="profile-contact"
                v-model="form.contact"
                name="contact"
                type="tel"
                class="so-input"
                :class="{ 'is-invalid': fieldErrors.contact }"
                :aria-invalid="fieldErrors.contact ? 'true' : 'false'"
                :aria-describedby="fieldErrors.contact ? 'profile-contact-error' : undefined"
                autocomplete="tel"
                @blur="validateField('contact')"
                @input="fieldErrors.contact = ''"
              />
              <div v-if="fieldErrors.contact" id="profile-contact-error" class="so-field-error">
                {{ fieldErrors.contact }}
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Right: Account Security & Password -->
      <div class="col-lg-5">
        <div class="so-card h-100 d-flex flex-column justify-content-between">
          <div>
            <div class="so-card-header">
              <h2 class="so-card-title d-inline-flex align-items-center gap-2">
                <span class="material-symbols-outlined" style="color: #a33e00; font-size: 1.15rem">lock</span>
                Account Security
              </h2>
              <span class="so-badge so-badge-blue">Active Trekker</span>
            </div>

            <fieldset class="p-4">
              <legend class="visually-hidden">Change Password</legend>
              <p class="small text-muted mb-3">
                Leave password fields blank to keep your current password.
              </p>

              <div class="mb-3">
                <label for="profile-new-password" class="so-label">
                  New Password <span class="text-muted fw-normal">(min. 6 chars)</span>
                </label>
                <div class="input-group">
                  <input
                    id="profile-new-password"
                    v-model="form.new_password"
                    name="new_password"
                    :type="showPassword ? 'text' : 'password'"
                    class="so-input"
                    style="border-top-right-radius: 0; border-bottom-right-radius: 0; flex: 1; width: auto"
                    :class="{ 'is-invalid': fieldErrors.new_password }"
                    :aria-invalid="fieldErrors.new_password ? 'true' : 'false'"
                    :aria-describedby="fieldErrors.new_password ? 'profile-newpw-error' : undefined"
                    autocomplete="new-password"
                    minlength="6"
                    @blur="validateField('new_password')"
                    @input="fieldErrors.new_password = ''"
                  />
                  <button
                    type="button"
                    class="so-btn-outline"
                    style="border-top-left-radius: 0; border-bottom-left-radius: 0; border-left: 0"
                    :aria-pressed="showPassword"
                    :aria-label="showPassword ? 'Hide passwords' : 'Show passwords'"
                    @click="showPassword = !showPassword"
                  >
                    {{ showPassword ? "Hide" : "Show" }}
                  </button>
                </div>
                <div v-if="fieldErrors.new_password" id="profile-newpw-error" class="so-field-error">
                  {{ fieldErrors.new_password }}
                </div>
              </div>

              <div>
                <label for="profile-confirm-password" class="so-label">
                  Confirm New Password
                </label>
                <input
                  id="profile-confirm-password"
                  v-model="form.confirm_password"
                  name="confirm_password"
                  :type="showPassword ? 'text' : 'password'"
                  class="so-input"
                  :class="{ 'is-invalid': fieldErrors.confirm_password }"
                  :aria-invalid="fieldErrors.confirm_password ? 'true' : 'false'"
                  :aria-describedby="fieldErrors.confirm_password ? 'profile-confpw-error' : undefined"
                  autocomplete="new-password"
                  minlength="6"
                  @blur="validateField('confirm_password')"
                  @input="fieldErrors.confirm_password = ''"
                />
                <div v-if="fieldErrors.confirm_password" id="profile-confpw-error" class="so-field-error">
                  {{ fieldErrors.confirm_password }}
                </div>
              </div>
            </fieldset>
          </div>

          <div
            class="px-4 py-3 d-flex justify-content-between align-items-center"
            style="background: #eff4ff; border-top: 1px solid #dce9ff"
          >
            <span class="small text-muted">JWT Role Verified</span>
            <button type="submit" class="so-btn-primary" :disabled="saving">
              {{ saving ? "Saving..." : "Save Profile Changes" }}
            </button>
          </div>
        </div>
      </div>
    </form>
  </div>
</template>
