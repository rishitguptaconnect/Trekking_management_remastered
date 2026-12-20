<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import api from "../../services/api";
import toast from "../../store/toast";

const staffList = ref([]);
const searchQuery = ref("");
const statusFilter = ref("all");
const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const staffDialog = ref(null);
const saving = ref(false);
const showPassword = ref(false);
const modalError = ref("");

const form = reactive({
  full_name: "",
  username: "",
  email: "",
  contact: "",
  password: "",
});

const fieldErrors = reactive({
  full_name: "",
  username: "",
  email: "",
  contact: "",
  password: "",
});

const filteredStaff = computed(() => {
  if (statusFilter.value === "active") {
    return staffList.value.filter((s) => !s.is_blacklisted);
  }
  if (statusFilter.value === "blacklisted") {
    return staffList.value.filter((s) => s.is_blacklisted);
  }
  return staffList.value;
});

const activeCount = computed(
  () => staffList.value.filter((s) => !s.is_blacklisted).length
);
const blacklistedCount = computed(
  () => staffList.value.filter((s) => s.is_blacklisted).length
);

function initials(name) {
  const parts = (name || "S").trim().split(/\s+/);
  return parts.length >= 2
    ? `${parts[0][0]}${parts[1][0]}`.toUpperCase()
    : (name || "ST").slice(0, 2).toUpperCase();
}

function clearFieldErrors() {
  for (const k of Object.keys(fieldErrors)) {
    fieldErrors[k] = "";
  }
}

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
        ? "Enter a valid email address (e.g. staff@example.com)."
        : "";
  } else if (name === "contact") {
    const c = form.contact.trim();
    fieldErrors.contact =
      c && !/^[0-9+\-\s()]{7,20}$/.test(c)
        ? "Enter a valid phone number (7–20 digits)."
        : "";
  } else if (name === "password") {
    fieldErrors.password = !form.password
      ? "Initial password is required."
      : form.password.length < 6
        ? "Password must be at least 6 characters long."
        : "";
  }
  return !fieldErrors[name];
}

function validateAll() {
  const keys = ["full_name", "username", "email", "contact", "password"];
  let firstBad = null;
  for (const k of keys) {
    if (!validateField(k) && !firstBad) {
      firstBad = k;
    }
  }
  return firstBad;
}

const domIds = {
  full_name: "staff-fullname",
  username: "staff-username",
  email: "staff-email",
  contact: "staff-contact",
  password: "staff-password",
};

function formatDate(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleDateString();
}

async function fetchStaff() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const qs = searchQuery.value.trim()
      ? `?q=${encodeURIComponent(searchQuery.value.trim())}`
      : "";
    const data = await api.get(`/admin/staff${qs}`);
    staffList.value = data.staff || [];
  } catch (err) {
    errorMessage.value = err.message || "Failed to load trek staff.";
  } finally {
    loading.value = false;
  }
}

function resetSearch() {
  searchQuery.value = "";
  statusFilter.value = "all";
  fetchStaff();
}

function openAddModal() {
  modalError.value = "";
  showPassword.value = false;
  clearFieldErrors();
  Object.assign(form, {
    full_name: "",
    username: "",
    email: "",
    contact: "",
    password: "",
  });
  staffDialog.value?.showModal();
}

function closeModal() {
  staffDialog.value?.close();
}

async function createStaff() {
  modalError.value = "";
  successMessage.value = "";

  const firstBad = validateAll();
  if (firstBad) {
    document.getElementById(domIds[firstBad])?.focus();
    return;
  }

  saving.value = true;
  try {
    const created = await api.post("/admin/staff", {
      full_name: form.full_name.trim(),
      username: form.username.trim(),
      email: form.email.trim(),
      contact: form.contact.trim(),
      password: form.password,
    });
    successMessage.value = `Created staff account for ${created.full_name} (@${created.username}).`;
    closeModal();
    toast.success(successMessage.value);
    await fetchStaff();
  } catch (err) {
    const serverFields = err.data?.field_errors || {};
    for (const [k, v] of Object.entries(serverFields)) {
      if (k in fieldErrors) fieldErrors[k] = v;
    }
    modalError.value = err.message || "Failed to create staff account.";
  } finally {
    saving.value = false;
  }
}

async function toggleBlacklist(staff) {
  errorMessage.value = "";
  successMessage.value = "";

  const action = staff.is_blacklisted ? "Restore" : "Blacklist";
  const warning = staff.is_blacklisted
    ? `Restore staff member "${staff.full_name}"?`
    : `Blacklist "${staff.full_name}"? Any non-completed treks assigned to them will be unassigned and reset to Pending.`;

  if (!window.confirm(warning)) {
    return;
  }

  try {
    const updated = await api.patch(`/admin/staff/${staff.id}/blacklist`, {});
    const idx = staffList.value.findIndex((s) => s.id === staff.id);
    if (idx !== -1) {
      staffList.value[idx] = updated;
    }
    if (updated.is_blacklisted) {
      successMessage.value = `Blacklisted "${updated.full_name}". Unassigned ${updated.unassigned_treks || 0} active trek(s).`;
    } else {
      successMessage.value = `${action}d "${updated.full_name}" successfully.`;
    }
    toast.success(successMessage.value);
  } catch (err) {
    errorMessage.value = err.message || "Failed to update staff status.";
    toast.error(errorMessage.value);
  }
}

onMounted(fetchStaff);
</script>

<template>
  <div>
    <div class="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
      <div>
        <span class="so-eyebrow-sm">Admin Portal</span>
        <h1 class="so-page-title">Field Staff &amp; Guides</h1>
        <p class="so-page-sub">
          Provision expedition leaders and manage active roster status
        </p>
      </div>
      <button type="button" class="so-btn-primary" @click="openAddModal">
        <span class="material-symbols-outlined" style="font-size: 1.1rem">person_add</span>
        Add Staff Member
      </button>
    </div>

    <div v-if="successMessage" class="alert alert-success py-2" role="status">
      {{ successMessage }}
    </div>
    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <div class="d-flex flex-wrap align-items-center justify-content-between gap-3 mb-3">
      <div class="so-tab-bar" role="group" aria-label="Filter staff by status">
        <button
          type="button"
          class="so-tab-pill"
          :class="{ 'is-active': statusFilter === 'all' }"
          @click="statusFilter = 'all'"
        >
          All Staff ({{ staffList.length }})
        </button>
        <button
          type="button"
          class="so-tab-pill"
          :class="{ 'is-active': statusFilter === 'active' }"
          @click="statusFilter = 'active'"
        >
          Active ({{ activeCount }})
        </button>
        <button
          type="button"
          class="so-tab-pill"
          :class="{ 'is-active': statusFilter === 'blacklisted' }"
          @click="statusFilter = 'blacklisted'"
        >
          Blacklisted ({{ blacklistedCount }})
        </button>
      </div>

      <span class="small text-muted fw-semibold">
        <span style="color: #1b4332">&bull;</span> {{ activeCount }} Active
        <span class="ms-2" style="color: #ba1a1a">&bull;</span> {{ blacklistedCount }} Blacklisted
      </span>
    </div>

    <search class="d-block mb-4">
      <form class="so-filter-bar row g-2 align-items-end" @submit.prevent="fetchStaff">
        <div class="col-md-9">
          <label for="staff-search" class="so-label">Search by Staff ID, Full Name, or Username</label>
          <div class="so-input-group-icon">
            <span class="material-symbols-outlined">search</span>
            <input
              id="staff-search"
              v-model="searchQuery"
              type="search"
              class="so-input"
              placeholder="e.g. 2 or Sherpa"
            />
          </div>
        </div>
        <div class="col-md-3 d-flex gap-2">
          <button type="submit" class="so-btn-primary flex-grow-1" :disabled="loading">
            Search
          </button>
          <button type="button" class="so-btn-outline" @click="resetSearch">
            Reset
          </button>
        </div>
      </form>
    </search>

    <div class="so-card">
      <div tabindex="0" role="region" aria-label="Trek staff table" class="so-table-wrap">
        <table class="so-table">
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Staff Member</th>
              <th scope="col">Email &amp; Contact</th>
              <th scope="col">Assigned Treks</th>
              <th scope="col">Joined</th>
              <th scope="col">Status</th>
              <th scope="col" class="text-end">Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="7" class="text-center text-muted py-5">Loading staff accounts...</td>
            </tr>
            <tr v-else-if="!filteredStaff.length">
              <td colspan="7" class="text-center text-muted py-5">No staff accounts found.</td>
            </tr>
            <tr v-for="staff in filteredStaff" :key="staff.id">
              <th scope="row" class="text-muted fw-semibold">#{{ staff.id }}</th>
              <td>
                <div class="d-flex align-items-center gap-2">
                  <span class="so-initials">{{ initials(staff.full_name) }}</span>
                  <div>
                    <div class="fw-bold" style="color: #012d1d">{{ staff.full_name }}</div>
                    <div class="text-muted small">@{{ staff.username }}</div>
                  </div>
                </div>
              </td>
              <td class="small">
                <div>{{ staff.email }}</div>
                <div class="text-muted">{{ staff.contact || "No contact" }}</div>
              </td>
              <td class="small">
                <strong>{{ staff.assigned_treks_count }}</strong> total
                <span class="text-muted">({{ staff.active_treks_count }} active)</span>
              </td>
              <td class="small text-muted">{{ formatDate(staff.created_at) }}</td>
              <td>
                <span
                  class="so-badge"
                  :class="staff.is_blacklisted ? 'so-badge-red' : 'so-badge-mint'"
                >
                  &bull; {{ staff.status_label }}
                </span>
              </td>
              <td class="text-end">
                <button
                  type="button"
                  :class="staff.is_blacklisted ? 'so-btn-success-outline' : 'so-btn-danger'"
                  @click="toggleBlacklist(staff)"
                >
                  {{ staff.is_blacklisted ? "Restore" : "Blacklist" }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Add Staff Member Modal -->
    <dialog ref="staffDialog" aria-labelledby="staff-dialog-title" class="so-dialog">
      <form novalidate @submit.prevent="createStaff">
        <div class="so-dialog-head">
          <div>
            <h1 id="staff-dialog-title" class="so-card-title" style="font-size: 1.08rem">
              Add Staff Member
            </h1>
            <div class="text-muted small">
              Register field personnel and provision login credentials
            </div>
          </div>
          <button type="button" class="btn-close" aria-label="Close dialog" @click="closeModal"></button>
        </div>

        <div class="p-4">
          <div v-if="modalError" class="alert alert-danger py-2" role="alert">
            {{ modalError }}
          </div>

          <div class="row g-3">
            <div class="col-md-6">
              <label for="staff-fullname" class="so-label">
                Full Name <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="staff-fullname"
                v-model="form.full_name"
                type="text"
                class="so-input"
                :class="{ 'is-invalid': fieldErrors.full_name }"
                :aria-invalid="fieldErrors.full_name ? 'true' : 'false'"
                :aria-describedby="fieldErrors.full_name ? 'staff-fn-error' : undefined"
                placeholder="e.g. Nima Gyalzen"
                autofocus
                required
                @blur="validateField('full_name')"
                @input="fieldErrors.full_name = ''"
              />
              <div v-if="fieldErrors.full_name" id="staff-fn-error" class="so-field-error">
                {{ fieldErrors.full_name }}
              </div>
            </div>

            <div class="col-md-6">
              <label for="staff-username" class="so-label">
                Username <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="staff-username"
                v-model="form.username"
                type="text"
                minlength="3"
                class="so-input"
                :class="{ 'is-invalid': fieldErrors.username }"
                :aria-invalid="fieldErrors.username ? 'true' : 'false'"
                :aria-describedby="fieldErrors.username ? 'staff-un-error' : undefined"
                placeholder="e.g. nima_guide"
                spellcheck="false"
                autocorrect="off"
                autocapitalize="none"
                required
                @blur="validateField('username')"
                @input="fieldErrors.username = ''"
              />
              <div v-if="fieldErrors.username" id="staff-un-error" class="so-field-error">
                {{ fieldErrors.username }}
              </div>
            </div>

            <div class="col-md-6">
              <label for="staff-email" class="so-label">
                Email Address <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="staff-email"
                v-model="form.email"
                type="email"
                inputmode="email"
                class="so-input"
                :class="{ 'is-invalid': fieldErrors.email }"
                :aria-invalid="fieldErrors.email ? 'true' : 'false'"
                :aria-describedby="fieldErrors.email ? 'staff-em-error' : undefined"
                placeholder="nima@summitops.io"
                spellcheck="false"
                required
                @blur="validateField('email')"
                @input="fieldErrors.email = ''"
              />
              <div v-if="fieldErrors.email" id="staff-em-error" class="so-field-error">
                {{ fieldErrors.email }}
              </div>
            </div>

            <div class="col-md-6">
              <label for="staff-contact" class="so-label">
                Contact Number <span class="text-muted fw-normal">(optional)</span>
              </label>
              <input
                id="staff-contact"
                v-model="form.contact"
                type="tel"
                class="so-input"
                :class="{ 'is-invalid': fieldErrors.contact }"
                :aria-invalid="fieldErrors.contact ? 'true' : 'false'"
                :aria-describedby="fieldErrors.contact ? 'staff-ct-error' : undefined"
                @blur="validateField('contact')"
                @input="fieldErrors.contact = ''"
              />
              <div v-if="fieldErrors.contact" id="staff-ct-error" class="so-field-error">
                {{ fieldErrors.contact }}
              </div>
            </div>

            <div class="col-12">
              <label for="staff-password" class="so-label">
                Initial Password <span class="text-muted fw-normal">(min. 6 characters)</span>
                <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <div class="input-group">
                <input
                  id="staff-password"
                  v-model="form.password"
                  :type="showPassword ? 'text' : 'password'"
                  class="so-input"
                  style="border-top-right-radius: 0; border-bottom-right-radius: 0; flex: 1; width: auto"
                  :class="{ 'is-invalid': fieldErrors.password }"
                  :aria-invalid="fieldErrors.password ? 'true' : 'false'"
                  :aria-describedby="fieldErrors.password ? 'staff-pw-error' : undefined"
                  autocomplete="new-password"
                  minlength="6"
                  required
                  @blur="validateField('password')"
                  @input="fieldErrors.password = ''"
                />
                <button
                  type="button"
                  class="so-btn-outline"
                  style="border-top-left-radius: 0; border-bottom-left-radius: 0; border-left: 0"
                  :aria-pressed="showPassword"
                  :aria-label="showPassword ? 'Hide password' : 'Show password'"
                  @click="showPassword = !showPassword"
                >
                  {{ showPassword ? "Hide" : "Show" }}
                </button>
              </div>
              <div v-if="fieldErrors.password" id="staff-pw-error" class="so-field-error">
                {{ fieldErrors.password }}
              </div>
            </div>
          </div>
        </div>

        <div class="so-dialog-foot">
          <button type="button" class="so-btn-outline" @click="closeModal">Cancel</button>
          <button type="submit" class="so-btn-primary" :disabled="saving">
            {{ saving ? "Creating..." : "Add to Roster" }}
          </button>
        </div>
      </form>
    </dialog>
  </div>
</template>
