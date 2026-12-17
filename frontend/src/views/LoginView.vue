<script setup>
import { reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import auth, { getDashboardPath } from "../store/auth";
import toast from "../store/toast";

const router = useRouter();
const route = useRoute();

const identifier = ref("");
const password = ref("");
const showPassword = ref(false);
const loading = ref(false);
const errorMessage = ref("");
const registeredNotice = ref(route.query.registered === "1");

const fieldErrors = reactive({
  identifier: "",
  password: "",
});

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
    const user = await auth.login(identifier.value.trim(), password.value);
    toast.success(`Welcome back, ${user.full_name}!`);
    router.push(getDashboardPath(user.role));
  } catch (err) {
    errorMessage.value = err.message || "Unable to sign in.";
    toast.error(errorMessage.value);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="card shadow-sm border-0 auth-card">
    <div class="card-body p-4">
      <h1 class="h4 mb-1 text-center">Sign In</h1>
      <p class="text-muted small text-center mb-4">
        Sign in as Admin, Trek Staff, or Trekker
      </p>

      <div v-if="registeredNotice" class="alert alert-success py-2" role="status">
        Trekker account created successfully. Please sign in.
      </div>

      <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
        {{ errorMessage }}
      </div>

      <form novalidate @submit.prevent="handleSubmit">
        <div class="mb-3">
          <label for="login-identifier" class="form-label">
            Username or Email <span class="text-danger" aria-hidden="true">*</span>
          </label>
          <input
            id="login-identifier"
            v-model="identifier"
            name="username"
            type="text"
            class="form-control"
            :class="{ 'is-invalid': fieldErrors.identifier }"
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
          <div
            v-if="fieldErrors.identifier"
            id="login-identifier-error"
            class="invalid-feedback d-block"
          >
            {{ fieldErrors.identifier }}
          </div>
        </div>

        <div class="mb-3">
          <label for="login-password" class="form-label">
            Password <span class="text-danger" aria-hidden="true">*</span>
          </label>
          <div class="input-group">
            <input
              id="login-password"
              v-model="password"
              name="password"
              :type="showPassword ? 'text' : 'password'"
              class="form-control"
              :class="{ 'is-invalid': fieldErrors.password }"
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
              class="btn btn-outline-secondary"
              :aria-pressed="showPassword"
              :aria-label="showPassword ? 'Hide password' : 'Show password'"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? "Hide" : "Show" }}
            </button>
          </div>
          <div
            v-if="fieldErrors.password"
            id="login-password-error"
            class="invalid-feedback d-block"
          >
            {{ fieldErrors.password }}
          </div>
        </div>

        <button
          type="submit"
          class="btn btn-primary w-100"
          :disabled="loading"
        >
          {{ loading ? "Signing In..." : "Sign In" }}
        </button>
      </form>

      <hr class="my-4" />

      <p class="text-center small mb-0">
        New trekker?
        <RouterLink to="/register">Create a Trekker account</RouterLink>
      </p>
    </div>
  </div>
</template>
