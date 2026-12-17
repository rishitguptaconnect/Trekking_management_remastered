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
  <div class="card shadow-sm border-0 auth-card">
    <div class="card-body p-4">
      <div class="text-center mb-3">
        <span class="badge bg-success mb-2">Trekkers Only</span>
        <h1 class="h4 mb-1">Create Trekker Account</h1>
        <p class="text-muted small mb-0">
          Self-registration is exclusively for Trekkers. Trek Staff accounts are provisioned by the Administrator.
        </p>
      </div>

      <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
        {{ errorMessage }}
      </div>

      <form novalidate @submit.prevent="handleSubmit">
        <div class="mb-3">
          <label for="reg-fullname" class="form-label">
            Full Name <span class="text-danger" aria-hidden="true">*</span>
          </label>
          <input
            id="reg-fullname"
            v-model="form.full_name"
            name="full-name"
            type="text"
            class="form-control"
            :class="{ 'is-invalid': fieldErrors.full_name }"
            :aria-invalid="fieldErrors.full_name ? 'true' : 'false'"
            :aria-describedby="fieldErrors.full_name ? 'reg-fullname-error' : undefined"
            autocomplete="name"
            enterkeyhint="next"
            required
            @blur="validateField('full_name')"
            @input="fieldErrors.full_name = ''"
          />
          <div
            v-if="fieldErrors.full_name"
            id="reg-fullname-error"
            class="invalid-feedback d-block"
          >
            {{ fieldErrors.full_name }}
          </div>
        </div>

        <div class="mb-3">
          <label for="reg-username" class="form-label">
            Username <span class="text-danger" aria-hidden="true">*</span>
          </label>
          <input
            id="reg-username"
            v-model="form.username"
            name="username"
            type="text"
            minlength="3"
            class="form-control"
            :class="{ 'is-invalid': fieldErrors.username }"
            :aria-invalid="fieldErrors.username ? 'true' : 'false'"
            :aria-describedby="fieldErrors.username ? 'reg-username-error' : undefined"
            autocomplete="username"
            spellcheck="false"
            autocorrect="off"
            autocapitalize="none"
            enterkeyhint="next"
            required
            @blur="validateField('username')"
            @input="fieldErrors.username = ''"
          />
          <div
            v-if="fieldErrors.username"
            id="reg-username-error"
            class="invalid-feedback d-block"
          >
            {{ fieldErrors.username }}
          </div>
        </div>

        <div class="mb-3">
          <label for="reg-email" class="form-label">
            Email Address <span class="text-danger" aria-hidden="true">*</span>
          </label>
          <input
            id="reg-email"
            v-model="form.email"
            name="email"
            type="email"
            inputmode="email"
            class="form-control"
            :class="{ 'is-invalid': fieldErrors.email }"
            :aria-invalid="fieldErrors.email ? 'true' : 'false'"
            :aria-describedby="fieldErrors.email ? 'reg-email-error' : undefined"
            autocomplete="email"
            spellcheck="false"
            enterkeyhint="next"
            required
            @blur="validateField('email')"
            @input="fieldErrors.email = ''"
          />
          <div
            v-if="fieldErrors.email"
            id="reg-email-error"
            class="invalid-feedback d-block"
          >
            {{ fieldErrors.email }}
          </div>
        </div>

        <div class="mb-3">
          <label for="reg-contact" class="form-label">
            Contact Number <span class="text-muted small">(optional)</span>
          </label>
          <input
            id="reg-contact"
            v-model="form.contact"
            name="tel"
            type="tel"
            class="form-control"
            :class="{ 'is-invalid': fieldErrors.contact }"
            :aria-invalid="fieldErrors.contact ? 'true' : 'false'"
            :aria-describedby="fieldErrors.contact ? 'reg-contact-error' : undefined"
            autocomplete="tel"
            enterkeyhint="next"
            @blur="validateField('contact')"
            @input="fieldErrors.contact = ''"
          />
          <div
            v-if="fieldErrors.contact"
            id="reg-contact-error"
            class="invalid-feedback d-block"
          >
            {{ fieldErrors.contact }}
          </div>
        </div>

        <div class="mb-3">
          <label for="reg-password" class="form-label">
            Password <span class="text-muted small">(min. 6 characters)</span>
            <span class="text-danger" aria-hidden="true">*</span>
          </label>
          <div class="input-group">
            <input
              id="reg-password"
              v-model="form.password"
              name="new-password"
              :type="showPassword ? 'text' : 'password'"
              class="form-control"
              :class="{ 'is-invalid': fieldErrors.password }"
              :aria-invalid="fieldErrors.password ? 'true' : 'false'"
              :aria-describedby="fieldErrors.password ? 'reg-password-error' : undefined"
              autocomplete="new-password"
              minlength="6"
              enterkeyhint="next"
              required
              @blur="validateField('password')"
              @input="fieldErrors.password = ''"
            />
            <button
              type="button"
              class="btn btn-outline-secondary"
              :aria-pressed="showPassword"
              :aria-label="showPassword ? 'Hide passwords' : 'Show passwords'"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? "Hide" : "Show" }}
            </button>
          </div>
          <div
            v-if="fieldErrors.password"
            id="reg-password-error"
            class="invalid-feedback d-block"
          >
            {{ fieldErrors.password }}
          </div>
        </div>

        <div class="mb-3">
          <label for="reg-confirm-password" class="form-label">
            Confirm Password <span class="text-danger" aria-hidden="true">*</span>
          </label>
          <input
            id="reg-confirm-password"
            v-model="form.confirm_password"
            name="confirm-password"
            :type="showPassword ? 'text' : 'password'"
            class="form-control"
            :class="{ 'is-invalid': fieldErrors.confirm_password }"
            :aria-invalid="fieldErrors.confirm_password ? 'true' : 'false'"
            :aria-describedby="
              fieldErrors.confirm_password ? 'reg-confirm-error' : undefined
            "
            autocomplete="new-password"
            minlength="6"
            enterkeyhint="done"
            required
            @blur="validateField('confirm_password')"
            @input="fieldErrors.confirm_password = ''"
          />
          <div
            v-if="fieldErrors.confirm_password"
            id="reg-confirm-error"
            class="invalid-feedback d-block"
          >
            {{ fieldErrors.confirm_password }}
          </div>
        </div>

        <button
          type="submit"
          class="btn btn-success w-100"
          :disabled="loading"
        >
          {{ loading ? "Creating Account..." : "Create Trekker Account" }}
        </button>
      </form>

      <hr class="my-4" />

      <p class="text-center small mb-0">
        Already registered?
        <RouterLink to="/login">Sign In</RouterLink>
      </p>
    </div>
  </div>
</template>
