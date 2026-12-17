<script setup>
import { onMounted, reactive, ref } from "vue";
import api from "../../services/api";
import toast from "../../store/toast";

const TREK_STATUSES = [
  "Pending",
  "Approved",
  "Open",
  "Closed",
  "Ongoing",
  "Completed",
];
const DIFFICULTIES = ["Easy", "Moderate", "Hard"];

const treks = ref([]);
const activeStaff = ref([]);
const loading = ref(false);
const errorMessage = ref("");
const successMessage = ref("");

const filters = reactive({
  q: "",
  status: "",
});

const trekDialog = ref(null);
const editingTrekId = ref(null);
const editingBookedCount = ref(0);
const saving = ref(false);
const modalError = ref("");

const form = reactive({
  name: "",
  location: "",
  difficulty: "Moderate",
  duration_days: 3,
  total_slots: 15,
  start_date: "",
  end_date: "",
  description: "",
  instructions: "",
});

const fieldErrors = reactive({
  name: "",
  location: "",
  difficulty: "",
  duration_days: "",
  total_slots: "",
  start_date: "",
  end_date: "",
  description: "",
});

function clearFieldErrors() {
  for (const key of Object.keys(fieldErrors)) {
    fieldErrors[key] = "";
  }
}

function validateField(name) {
  if (name === "name") {
    fieldErrors.name = form.name.trim() ? "" : "Trek name is required.";
  } else if (name === "location") {
    fieldErrors.location = form.location.trim() ? "" : "Location is required.";
  } else if (name === "difficulty") {
    fieldErrors.difficulty = DIFFICULTIES.includes(form.difficulty)
      ? ""
      : "Select a valid difficulty level.";
  } else if (name === "duration_days") {
    const d = Number(form.duration_days);
    fieldErrors.duration_days =
      !Number.isInteger(d) || d < 1
        ? "Duration must be at least 1 day."
        : "";
  } else if (name === "total_slots") {
    const s = Number(form.total_slots);
    const minSlots = Math.max(1, editingBookedCount.value);
    fieldErrors.total_slots =
      !Number.isInteger(s) || s < minSlots
        ? editingBookedCount.value > 0
          ? `Total slots cannot be less than active bookings (${editingBookedCount.value}).`
          : "Total slots must be at least 1."
        : "";
  } else if (name === "start_date") {
    fieldErrors.start_date = form.start_date ? "" : "Start date is required.";
    if (form.end_date) {
      fieldErrors.end_date =
        form.end_date < form.start_date
          ? "End date must be on or after start date."
          : "";
    }
  } else if (name === "end_date") {
    fieldErrors.end_date = !form.end_date
      ? "End date is required."
      : form.start_date && form.end_date < form.start_date
        ? "End date must be on or after start date."
        : "";
  } else if (name === "description") {
    fieldErrors.description = form.description.trim()
      ? ""
      : "Description is required.";
  }
  return !fieldErrors[name];
}

function validateAll() {
  const keys = [
    "name",
    "location",
    "difficulty",
    "duration_days",
    "total_slots",
    "start_date",
    "end_date",
    "description",
  ];
  let firstBad = null;
  for (const k of keys) {
    if (!validateField(k) && !firstBad) {
      firstBad = k;
    }
  }
  return firstBad;
}

const domIds = {
  name: "trek-name",
  location: "trek-location",
  difficulty: "trek-difficulty",
  duration_days: "trek-duration",
  total_slots: "trek-slots",
  start_date: "trek-start",
  end_date: "trek-end",
  description: "trek-desc",
};

function statusBadgeClass(status) {
  const map = {
    Pending: "bg-warning text-dark",
    Approved: "bg-info text-dark",
    Open: "bg-success",
    Closed: "bg-secondary",
    Ongoing: "bg-primary",
    Completed: "bg-dark",
  };
  return map[status] || "bg-secondary";
}

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "bg-success";
  if (diff === "Moderate") return "bg-warning text-dark";
  if (diff === "Hard") return "bg-danger";
  return "bg-secondary";
}

async function fetchTreks() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const params = new URLSearchParams();
    if (filters.q.trim()) params.set("q", filters.q.trim());
    if (filters.status) params.set("status", filters.status);
    const qs = params.toString() ? `?${params.toString()}` : "";

    const data = await api.get(`/admin/treks${qs}`);
    treks.value = data.treks || [];
    activeStaff.value = data.active_staff || [];
  } catch (err) {
    errorMessage.value = err.message || "Failed to load treks.";
  } finally {
    loading.value = false;
  }
}

function resetFilters() {
  filters.q = "";
  filters.status = "";
  fetchTreks();
}

function openCreateModal() {
  editingTrekId.value = null;
  editingBookedCount.value = 0;
  modalError.value = "";
  clearFieldErrors();
  Object.assign(form, {
    name: "",
    location: "",
    difficulty: "Moderate",
    duration_days: 3,
    total_slots: 15,
    start_date: "",
    end_date: "",
    description: "",
    instructions: "",
  });
  trekDialog.value?.showModal();
}

function openEditModal(trek) {
  editingTrekId.value = trek.id;
  editingBookedCount.value = trek.booked_count || 0;
  modalError.value = "";
  clearFieldErrors();
  Object.assign(form, {
    name: trek.name,
    location: trek.location,
    difficulty: trek.difficulty,
    duration_days: trek.duration_days,
    total_slots: trek.total_slots,
    start_date: trek.start_date || "",
    end_date: trek.end_date || "",
    description: trek.description || "",
    instructions: trek.instructions || "",
  });
  trekDialog.value?.showModal();
}

function closeModal() {
  trekDialog.value?.close();
}

async function saveTrek() {
  modalError.value = "";
  successMessage.value = "";

  const firstBad = validateAll();
  if (firstBad) {
    document.getElementById(domIds[firstBad])?.focus();
    return;
  }

  saving.value = true;
  const payload = {
    name: form.name.trim(),
    location: form.location.trim(),
    difficulty: form.difficulty,
    duration_days: Number(form.duration_days),
    total_slots: Number(form.total_slots),
    start_date: form.start_date,
    end_date: form.end_date,
    description: form.description.trim(),
    instructions: form.instructions.trim(),
  };

  try {
    if (editingTrekId.value) {
      await api.put(`/admin/treks/${editingTrekId.value}`, payload);
      successMessage.value = "Trek updated successfully.";
    } else {
      await api.post("/admin/treks", payload);
      successMessage.value = "Trek created with Pending status.";
    }
    closeModal();
    toast.success(successMessage.value);
    await fetchTreks();
  } catch (err) {
    modalError.value = err.message || "Failed to save trek.";
  } finally {
    saving.value = false;
  }
}

async function handleAssignStaff(trek, rawValue) {
  errorMessage.value = "";
  successMessage.value = "";
  const staffId = rawValue === "" ? null : Number(rawValue);

  try {
    const updated = await api.patch(`/admin/treks/${trek.id}/assign`, {
      staff_id: staffId,
    });
    const idx = treks.value.findIndex((t) => t.id === trek.id);
    if (idx !== -1) {
      treks.value[idx] = updated;
    }
    successMessage.value = staffId
      ? `Assigned staff to "${updated.name}" (Status: ${updated.status}).`
      : `Unassigned staff from "${updated.name}" (Status reset to Pending).`;
    toast.success(successMessage.value);
  } catch (err) {
    errorMessage.value = err.message || "Failed to update staff assignment.";
    toast.error(errorMessage.value);
    await fetchTreks();
  }
}

async function handleDeleteTrek(trek) {
  errorMessage.value = "";
  successMessage.value = "";

  if (!window.confirm(`Delete trek "${trek.name}" (#${trek.id})?`)) {
    return;
  }

  try {
    await api.delete(`/admin/treks/${trek.id}`);
    successMessage.value = `Trek "${trek.name}" deleted.`;
    toast.success(successMessage.value);
    await fetchTreks();
  } catch (err) {
    errorMessage.value = err.message || "Unable to delete trek.";
    toast.error(errorMessage.value);
  }
}

function isStaffInActiveList(staffId) {
  return activeStaff.value.some((s) => s.id === staffId);
}

onMounted(fetchTreks);
</script>

<template>
  <div>
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
      <div>
        <h1 class="h3 mb-0">Trek Management</h1>
        <p class="text-muted small mb-0">
          Create, edit, assign Trek Staff, and manage treks
        </p>
      </div>
      <button type="button" class="btn btn-primary" @click="openCreateModal">
        + Create Trek
      </button>
    </div>

    <div v-if="successMessage" class="alert alert-success py-2" role="status">
      {{ successMessage }}
    </div>
    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <search class="d-block mb-4">
      <form class="card shadow-sm border-0" @submit.prevent="fetchTreks">
        <div class="card-body row g-2 align-items-end">
          <div class="col-md-5">
            <label for="trek-search" class="form-label small mb-1">
              Search by Trek ID or Name
            </label>
            <input
              id="trek-search"
              v-model="filters.q"
              type="search"
              class="form-control"
              placeholder="e.g. 1 or Kedarkantha"
            />
          </div>
          <div class="col-md-4">
            <label for="trek-status-filter" class="form-label small mb-1">
              Filter by Status
            </label>
            <select
              id="trek-status-filter"
              v-model="filters.status"
              class="form-select"
              @change="fetchTreks"
            >
              <option value="">All Statuses</option>
              <option v-for="st in TREK_STATUSES" :key="st" :value="st">
                {{ st }}
              </option>
            </select>
          </div>
          <div class="col-md-3 d-flex gap-2">
            <button
              type="submit"
              class="btn btn-dark flex-grow-1"
              :disabled="loading"
            >
              Search
            </button>
            <button
              type="button"
              class="btn btn-outline-secondary"
              @click="resetFilters"
            >
              Reset
            </button>
          </div>
        </div>
      </form>
    </search>

    <div class="card shadow-sm border-0">
      <div
        tabindex="0"
        role="region"
        aria-label="Treks table"
        class="table-responsive table-region"
      >
        <table class="table table-hover align-middle mb-0">
          <thead class="table-light">
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Trek &amp; Location</th>
              <th scope="col">Schedule</th>
              <th scope="col">Difficulty</th>
              <th scope="col">Slots</th>
              <th scope="col">Status</th>
              <th scope="col" style="min-width: 210px">Assigned Staff</th>
              <th scope="col" class="text-end">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="8" class="text-center text-muted py-4">
                Loading treks...
              </td>
            </tr>
            <tr v-else-if="!treks.length">
              <td colspan="8" class="text-center text-muted py-4">
                No treks match your filters.
              </td>
            </tr>
            <tr v-for="trek in treks" :key="trek.id">
              <th scope="row">#{{ trek.id }}</th>
              <td>
                <div class="fw-semibold">{{ trek.name }}</div>
                <div class="text-muted small">{{ trek.location }}</div>
              </td>
              <td class="small">
                <div>{{ trek.start_date }} &rarr; {{ trek.end_date }}</div>
                <div class="text-muted">{{ trek.duration_days }} day(s)</div>
              </td>
              <td>
                <span class="badge" :class="difficultyBadgeClass(trek.difficulty)">
                  {{ trek.difficulty }}
                </span>
              </td>
              <td class="small">
                <div>
                  <strong>{{ trek.booked_count }}</strong> / {{ trek.total_slots }} booked
                </div>
                <div class="text-muted">{{ trek.available_slots }} available</div>
              </td>
              <td>
                <span class="badge" :class="statusBadgeClass(trek.status)">
                  {{ trek.status }}
                </span>
              </td>
              <td>
                <select
                  class="form-select form-select-sm"
                  :aria-label="`Assign staff for ${trek.name}`"
                  :value="trek.assigned_staff_id ?? ''"
                  :disabled="trek.status === 'Completed'"
                  @change="handleAssignStaff(trek, $event.target.value)"
                >
                  <option value="">-- Unassigned --</option>
                  <option
                    v-if="
                      trek.assigned_staff_id &&
                      !isStaffInActiveList(trek.assigned_staff_id)
                    "
                    :value="trek.assigned_staff_id"
                    disabled
                  >
                    {{
                      trek.assigned_staff?.full_name ||
                      `Staff #${trek.assigned_staff_id}`
                    }}
                    (Blacklisted)
                  </option>
                  <option
                    v-for="staff in activeStaff"
                    :key="staff.id"
                    :value="staff.id"
                  >
                    {{ staff.full_name }}
                  </option>
                </select>
              </td>
              <td class="text-end">
                <div class="btn-group btn-group-sm">
                  <button
                    type="button"
                    class="btn btn-outline-primary"
                    @click="openEditModal(trek)"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    class="btn btn-outline-danger"
                    @click="handleDeleteTrek(trek)"
                  >
                    Delete
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <dialog
      ref="trekDialog"
      aria-labelledby="trek-dialog-title"
      class="app-dialog border-0 rounded-3 shadow p-0"
    >
      <form novalidate @submit.prevent="saveTrek">
        <div class="p-3 border-bottom d-flex justify-content-between align-items-center bg-light">
          <h1 id="trek-dialog-title" class="h5 mb-0">
            {{ editingTrekId ? `Edit Trek #${editingTrekId}` : "Create New Trek" }}
          </h1>
          <button
            type="button"
            class="btn-close"
            aria-label="Close dialog"
            @click="closeModal"
          ></button>
        </div>

        <div class="p-4">
          <div v-if="modalError" class="alert alert-danger py-2" role="alert">
            {{ modalError }}
          </div>

          <div class="row g-3">
            <div class="col-md-6">
              <label for="trek-name" class="form-label">
                Trek Name <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="trek-name"
                v-model="form.name"
                type="text"
                class="form-control"
                :class="{ 'is-invalid': fieldErrors.name }"
                :aria-invalid="fieldErrors.name ? 'true' : 'false'"
                :aria-describedby="fieldErrors.name ? 'trek-name-error' : undefined"
                autofocus
                required
                @blur="validateField('name')"
                @input="fieldErrors.name = ''"
              />
              <div
                v-if="fieldErrors.name"
                id="trek-name-error"
                class="invalid-feedback d-block"
              >
                {{ fieldErrors.name }}
              </div>
            </div>

            <div class="col-md-6">
              <label for="trek-location" class="form-label">
                Location <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="trek-location"
                v-model="form.location"
                type="text"
                class="form-control"
                :class="{ 'is-invalid': fieldErrors.location }"
                :aria-invalid="fieldErrors.location ? 'true' : 'false'"
                :aria-describedby="fieldErrors.location ? 'trek-loc-error' : undefined"
                required
                @blur="validateField('location')"
                @input="fieldErrors.location = ''"
              />
              <div
                v-if="fieldErrors.location"
                id="trek-loc-error"
                class="invalid-feedback d-block"
              >
                {{ fieldErrors.location }}
              </div>
            </div>

            <div class="col-md-4">
              <label for="trek-difficulty" class="form-label">
                Difficulty <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <select
                id="trek-difficulty"
                v-model="form.difficulty"
                class="form-select"
                :class="{ 'is-invalid': fieldErrors.difficulty }"
                :aria-invalid="fieldErrors.difficulty ? 'true' : 'false'"
                required
                @blur="validateField('difficulty')"
                @change="fieldErrors.difficulty = ''"
              >
                <option v-for="diff in DIFFICULTIES" :key="diff" :value="diff">
                  {{ diff }}
                </option>
              </select>
              <div
                v-if="fieldErrors.difficulty"
                class="invalid-feedback d-block"
              >
                {{ fieldErrors.difficulty }}
              </div>
            </div>

            <div class="col-md-4">
              <label for="trek-duration" class="form-label">
                Duration (Days) <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="trek-duration"
                v-model.number="form.duration_days"
                type="number"
                min="1"
                class="form-control"
                :class="{ 'is-invalid': fieldErrors.duration_days }"
                :aria-invalid="fieldErrors.duration_days ? 'true' : 'false'"
                :aria-describedby="
                  fieldErrors.duration_days ? 'trek-dur-error' : undefined
                "
                required
                @blur="validateField('duration_days')"
                @input="fieldErrors.duration_days = ''"
              />
              <div
                v-if="fieldErrors.duration_days"
                id="trek-dur-error"
                class="invalid-feedback d-block"
              >
                {{ fieldErrors.duration_days }}
              </div>
            </div>

            <div class="col-md-4">
              <label for="trek-slots" class="form-label">
                Total Slots <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="trek-slots"
                v-model.number="form.total_slots"
                type="number"
                :min="Math.max(1, editingBookedCount)"
                class="form-control"
                :class="{ 'is-invalid': fieldErrors.total_slots }"
                :aria-invalid="fieldErrors.total_slots ? 'true' : 'false'"
                :aria-describedby="
                  fieldErrors.total_slots ? 'trek-slots-error' : undefined
                "
                required
                @blur="validateField('total_slots')"
                @input="fieldErrors.total_slots = ''"
              />
              <div
                v-if="fieldErrors.total_slots"
                id="trek-slots-error"
                class="invalid-feedback d-block"
              >
                {{ fieldErrors.total_slots }}
              </div>
            </div>

            <div class="col-md-6">
              <label for="trek-start" class="form-label">
                Start Date <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="trek-start"
                v-model="form.start_date"
                type="date"
                class="form-control"
                :class="{ 'is-invalid': fieldErrors.start_date }"
                :aria-invalid="fieldErrors.start_date ? 'true' : 'false'"
                :aria-describedby="
                  fieldErrors.start_date ? 'trek-start-error' : undefined
                "
                required
                @blur="validateField('start_date')"
                @input="fieldErrors.start_date = ''"
              />
              <div
                v-if="fieldErrors.start_date"
                id="trek-start-error"
                class="invalid-feedback d-block"
              >
                {{ fieldErrors.start_date }}
              </div>
            </div>

            <div class="col-md-6">
              <label for="trek-end" class="form-label">
                End Date <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="trek-end"
                v-model="form.end_date"
                type="date"
                :min="form.start_date || undefined"
                class="form-control"
                :class="{ 'is-invalid': fieldErrors.end_date }"
                :aria-invalid="fieldErrors.end_date ? 'true' : 'false'"
                :aria-describedby="
                  fieldErrors.end_date ? 'trek-end-error' : undefined
                "
                required
                @blur="validateField('end_date')"
                @input="fieldErrors.end_date = ''"
              />
              <div
                v-if="fieldErrors.end_date"
                id="trek-end-error"
                class="invalid-feedback d-block"
              >
                {{ fieldErrors.end_date }}
              </div>
            </div>

            <div class="col-12">
              <label for="trek-desc" class="form-label">
                Description <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <textarea
                id="trek-desc"
                v-model="form.description"
                rows="3"
                class="form-control"
                :class="{ 'is-invalid': fieldErrors.description }"
                :aria-invalid="fieldErrors.description ? 'true' : 'false'"
                :aria-describedby="
                  fieldErrors.description ? 'trek-desc-error' : undefined
                "
                required
                @blur="validateField('description')"
                @input="fieldErrors.description = ''"
              ></textarea>
              <div
                v-if="fieldErrors.description"
                id="trek-desc-error"
                class="invalid-feedback d-block"
              >
                {{ fieldErrors.description }}
              </div>
            </div>

            <div class="col-12">
              <label for="trek-instructions" class="form-label">
                Trekker Instructions <span class="text-muted small">(optional)</span>
              </label>
              <textarea
                id="trek-instructions"
                v-model="form.instructions"
                rows="2"
                class="form-control"
              ></textarea>
            </div>
          </div>
        </div>

        <div class="p-3 border-top bg-light d-flex justify-content-end gap-2">
          <button
            type="button"
            class="btn btn-outline-secondary"
            @click="closeModal"
          >
            Cancel
          </button>
          <button type="submit" class="btn btn-primary" :disabled="saving">
            {{ saving ? "Saving..." : editingTrekId ? "Save Changes" : "Create Trek" }}
          </button>
        </div>
      </form>
    </dialog>
  </div>
</template>
