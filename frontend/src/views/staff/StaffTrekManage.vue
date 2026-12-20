<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import api from "../../services/api";
import toast from "../../store/toast";

const route = useRoute();
const trekId = computed(() => route.params.id);

const LIFECYCLE_STEPS = ["Approved", "Open", "Closed", "Ongoing", "Completed"];

const trek = ref(null);
const allowedNextStatuses = ref([]);
const maxAvailableSlots = ref(0);
const participants = ref([]);

const slotInput = ref(0);
const slotError = ref("");
const loading = ref(true);
const updatingSlots = ref(false);
const updatingStatus = ref(false);
const cancellingId = ref(null);
const errorMessage = ref("");
const successMessage = ref("");

function statusBadgeClass(status) {
  const map = {
    Pending: "so-badge-orange",
    Approved: "so-badge-blue",
    Open: "so-badge-mint",
    Closed: "so-badge-slate",
    Ongoing: "so-badge-blue",
    Completed: "so-badge-dark",
    Booked: "so-badge-mint",
    Cancelled: "so-badge-red",
  };
  return map[status] || "so-badge-slate";
}

function statusButtonConfig(nextStatus) {
  const configs = {
    Open: { label: "Open Registrations", btnClass: "so-btn-primary" },
    Closed: { label: "Close Registrations", btnClass: "so-btn-outline" },
    Ongoing: { label: "Mark as Ongoing", btnClass: "so-btn-secondary" },
    Completed: { label: "Mark as Completed", btnClass: "so-btn-primary" },
  };
  return configs[nextStatus] || { label: `Set ${nextStatus}`, btnClass: "so-btn-outline" };
}

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "so-badge-mint";
  if (diff === "Moderate") return "so-badge-orange";
  if (diff === "Hard") return "so-badge-red";
  return "so-badge-slate";
}

function paymentBadgeClass(status) {
  if (status === "Paid") return "so-badge-mint";
  if (status === "Refunded") return "so-badge-orange";
  return "so-badge-slate";
}

function initials(name) {
  const parts = (name || "P").trim().split(/\s+/);
  return parts.length >= 2
    ? `${parts[0][0]}${parts[1][0]}`.toUpperCase()
    : (name || "PT").slice(0, 2).toUpperCase();
}

function formatDateTime(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString();
}

function applyDetailPayload(data) {
  trek.value = data.trek;
  allowedNextStatuses.value = data.allowed_next_statuses || [];
  maxAvailableSlots.value =
    data.max_available_slots ??
    Math.max(0, (data.trek?.total_slots || 0) - (data.trek?.booked_count || 0));
  participants.value = data.participants || [];
  slotInput.value = data.trek?.available_slots ?? 0;
  slotError.value = "";
}

async function fetchTrekDetail() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const data = await api.get(`/staff/treks/${trekId.value}`);
    applyDetailPayload(data);
  } catch (err) {
    errorMessage.value = err.message || "Failed to load trek details.";
  } finally {
    loading.value = false;
  }
}

function validateSlots() {
  const val = Number(slotInput.value);
  if (!Number.isInteger(val) || slotInput.value === "" || slotInput.value === null) {
    slotError.value = "Please enter a whole number.";
    return false;
  }
  if (val < 0 || val > maxAvailableSlots.value) {
    slotError.value = `Available slots must be between 0 and ${maxAvailableSlots.value}.`;
    return false;
  }
  slotError.value = "";
  return true;
}

async function handleUpdateSlots() {
  errorMessage.value = "";
  successMessage.value = "";
  if (!validateSlots()) return;

  updatingSlots.value = true;
  try {
    const data = await api.patch(`/staff/treks/${trekId.value}/slots`, {
      available_slots: Number(slotInput.value),
    });
    applyDetailPayload(data);
    successMessage.value = `Updated available slots to ${trek.value.available_slots}.`;
    toast.success(successMessage.value);
  } catch (err) {
    slotError.value = err.message || "Failed to update slots.";
    toast.error(slotError.value);
  } finally {
    updatingSlots.value = false;
  }
}

async function handleTransitionStatus(nextStatus) {
  errorMessage.value = "";
  successMessage.value = "";

  const confirmText =
    nextStatus === "Completed"
      ? `Mark "${trek.value.name}" as Completed? All active Booked participants will be marked Completed and available slots will be set to 0.`
      : `Change trek status from "${trek.value.status}" to "${nextStatus}"?`;

  if (!window.confirm(confirmText)) return;

  updatingStatus.value = true;
  try {
    const data = await api.patch(`/staff/treks/${trekId.value}/status`, {
      status: nextStatus,
    });
    applyDetailPayload(data);
    successMessage.value = `Trek status updated to "${nextStatus}".`;
    toast.success(successMessage.value);
  } catch (err) {
    errorMessage.value = err.message || "Failed to update trek status.";
    toast.error(errorMessage.value);
  } finally {
    updatingStatus.value = false;
  }
}

async function handleCancelParticipant(booking) {
  errorMessage.value = "";
  successMessage.value = "";

  const name = booking.user?.full_name || `User #${booking.user_id}`;
  if (
    !window.confirm(
      `Cancel booking #${booking.id} for ${name}? This will restore 1 available slot.`
    )
  ) {
    return;
  }

  cancellingId.value = booking.id;
  try {
    const data = await api.patch(
      `/staff/treks/${trekId.value}/participants/${booking.id}/cancel`,
      {}
    );
    applyDetailPayload(data);
    successMessage.value = `Cancelled booking #${booking.id} for ${name}.`;
    toast.success(successMessage.value);
  } catch (err) {
    errorMessage.value = err.message || "Failed to cancel participant booking.";
    toast.error(errorMessage.value);
  } finally {
    cancellingId.value = null;
  }
}

onMounted(fetchTrekDetail);
</script>

<template>
  <div>
    <div class="mb-3">
      <RouterLink to="/staff/dashboard" class="text-decoration-none small fw-semibold" style="color: #1b4332">
        &larr; Back to Assigned Treks
      </RouterLink>
    </div>

    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>
    <div v-if="successMessage" class="alert alert-success py-2" role="status">
      {{ successMessage }}
    </div>

    <div v-if="loading && !trek" class="so-card p-5 text-center text-muted">
      Loading trek operations...
    </div>

    <template v-else-if="trek">
      <!-- Expedition Hero Card -->
      <div class="so-card mb-4" style="border-left: 4px solid #012d1d">
        <div class="p-4">
          <div class="d-flex flex-wrap justify-content-between align-items-start gap-3 mb-2">
            <div>
              <div class="d-flex flex-wrap align-items-center gap-2 mb-1">
                <h1 class="so-page-title">{{ trek.name }}</h1>
                <span class="text-muted fw-semibold">#{{ trek.id }}</span>
                <span class="so-badge" :class="statusBadgeClass(trek.status)">
                  &bull; {{ trek.status }}
                </span>
              </div>
              <div class="d-flex flex-wrap gap-3 text-muted small mt-1">
                <span class="d-inline-flex align-items-center gap-1">
                  <span class="material-symbols-outlined" style="font-size: 0.95rem">location_on</span>
                  {{ trek.location }}
                </span>
                <span class="d-inline-flex align-items-center gap-1">
                  <span class="material-symbols-outlined" style="font-size: 0.95rem">calendar_month</span>
                  {{ trek.start_date }} &rarr; {{ trek.end_date }} ({{ trek.duration_days }} day(s))
                </span>
                <span class="d-inline-flex align-items-center gap-1">
                  <span class="material-symbols-outlined" style="font-size: 0.95rem">groups</span>
                  {{ trek.booked_count }} / {{ trek.total_slots }} Registered
                </span>
              </div>
            </div>
            <span class="so-badge py-2 px-3" :class="difficultyBadgeClass(trek.difficulty)">
              {{ trek.difficulty }} Difficulty
            </span>
          </div>

          <p class="mt-3 mb-2 small" style="color: #414844; max-width: 900px">
            {{ trek.description }}
          </p>

          <div
            v-if="trek.instructions"
            class="mt-3 p-3 rounded-2 small d-flex align-items-start gap-2"
            style="background: #ffdbcd; color: #7c2e00"
          >
            <span class="material-symbols-outlined" style="font-size: 1.05rem">info</span>
            <span><strong>Instructions:</strong> {{ trek.instructions }}</span>
          </div>
        </div>
      </div>

      <!-- 2-Column Operational Controls -->
      <div class="row g-4 mb-4">
        <!-- Slot Availability Control -->
        <div class="col-lg-6">
          <div class="so-card h-100">
            <div class="so-card-header">
              <h2 id="slots-form-heading" class="so-card-title d-inline-flex align-items-center gap-2">
                <span class="material-symbols-outlined" style="color: #1b4332; font-size: 1.15rem">tune</span>
                Slot Availability Control
              </h2>
              <span class="so-badge so-badge-blue">Atomic Lock</span>
            </div>
            <div class="p-4">
              <div class="row g-2 mb-3 text-center">
                <div class="col-4">
                  <div class="p-2 rounded-2" style="background: #eff4ff">
                    <div class="small text-muted" style="font-size: 0.65rem; font-weight: 700">TOTAL</div>
                    <div class="fw-bold fs-5" style="color: #012d1d">{{ trek.total_slots }}</div>
                  </div>
                </div>
                <div class="col-4">
                  <div class="p-2 rounded-2" style="background: #eff4ff">
                    <div class="small text-muted" style="font-size: 0.65rem; font-weight: 700">REGISTERED</div>
                    <div class="fw-bold fs-5" style="color: #012d1d">{{ trek.booked_count }}</div>
                  </div>
                </div>
                <div class="col-4">
                  <div class="p-2 rounded-2" style="background: #c1ecd4">
                    <div class="small" style="font-size: 0.65rem; font-weight: 700; color: #002114">OPEN</div>
                    <div class="fw-bold fs-5" style="color: #012d1d">{{ trek.available_slots }}</div>
                  </div>
                </div>
              </div>

              <div v-if="trek.status === 'Completed'" class="alert alert-secondary py-2 mb-0 small">
                This trek is Completed. Slot capacity is locked at 0.
              </div>

              <form
                v-else
                aria-labelledby="slots-form-heading"
                novalidate
                @submit.prevent="handleUpdateSlots"
              >
                <div class="mb-3">
                  <label for="available-slots-input" class="so-label">
                    Available Slots (0 &ndash; {{ maxAvailableSlots }})
                  </label>
                  <input
                    id="available-slots-input"
                    v-model.number="slotInput"
                    name="available_slots"
                    type="number"
                    min="0"
                    :max="maxAvailableSlots"
                    class="so-input"
                    :class="{ 'is-invalid': slotError }"
                    :aria-invalid="slotError ? 'true' : 'false'"
                    :aria-describedby="slotError ? 'slots-help slots-error' : 'slots-help'"
                    required
                    @blur="validateSlots"
                    @input="slotError = ''"
                  />
                  <div id="slots-help" class="form-text small">
                    Maximum openable slots: {{ maxAvailableSlots }} (Total
                    {{ trek.total_slots }} minus {{ trek.booked_count }} registered).
                  </div>
                  <div v-if="slotError" id="slots-error" class="so-field-error">
                    {{ slotError }}
                  </div>
                </div>

                <button type="submit" class="so-btn-primary" :disabled="updatingSlots">
                  <span class="material-symbols-outlined" style="font-size: 1rem">save</span>
                  {{ updatingSlots ? "Updating..." : "Save Available Slots" }}
                </button>
              </form>
            </div>
          </div>
        </div>

        <!-- Status Transition Actions -->
        <div class="col-lg-6">
          <div class="so-card h-100 d-flex flex-column">
            <div class="so-card-header">
              <h2 class="so-card-title d-inline-flex align-items-center gap-2">
                <span class="material-symbols-outlined" style="color: #a33e00; font-size: 1.15rem">alt_route</span>
                Lifecycle &amp; Status Transitions
              </h2>
              <span class="so-badge" :class="statusBadgeClass(trek.status)">{{ trek.status }}</span>
            </div>
            <div class="p-4 flex-grow-1 d-flex flex-column justify-content-between">
              <div>
                <div class="d-flex flex-wrap gap-1 mb-4">
                  <span
                    v-for="step in LIFECYCLE_STEPS"
                    :key="step"
                    class="so-badge"
                    :class="step === trek.status ? 'so-badge-dark' : 'so-badge-slate'"
                  >
                    {{ step }}
                  </span>
                </div>

                <div v-if="allowedNextStatuses.length" class="d-flex flex-wrap gap-2">
                  <button
                    v-for="nextSt in allowedNextStatuses"
                    :key="nextSt"
                    type="button"
                    :class="statusButtonConfig(nextSt).btnClass"
                    :disabled="updatingStatus"
                    @click="handleTransitionStatus(nextSt)"
                  >
                    {{ statusButtonConfig(nextSt).label }}
                  </button>
                </div>

                <div v-else class="alert alert-secondary py-2 mb-0 small">
                  No further status transitions are available for
                  <strong>{{ trek.status }}</strong> treks.
                </div>
              </div>

              <div class="small text-muted mt-4 pt-2 border-top">
                Allowed lifecycle: Approved &rarr; Open &harr; Closed &rarr; Ongoing &rarr; Completed
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Participant Roster Table -->
      <div class="so-card">
        <div class="so-card-header">
          <h2 class="so-card-title d-inline-flex align-items-center gap-2">
            <span class="material-symbols-outlined" style="color: #1b4332; font-size: 1.15rem">groups</span>
            Participant Roster &amp; Bookings
          </h2>
          <span class="so-badge so-badge-blue">{{ participants.length }} record(s)</span>
        </div>

        <div tabindex="0" role="region" aria-label="Participant bookings" class="so-table-wrap">
          <table class="so-table">
            <thead>
              <tr>
                <th scope="col">Booking ID</th>
                <th scope="col">Participant</th>
                <th scope="col">Email</th>
                <th scope="col">Contact</th>
                <th scope="col">Booked On</th>
                <th scope="col">Status</th>
                <th scope="col">Payment</th>
                <th scope="col" class="text-end">Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="!participants.length">
                <td colspan="8" class="text-center text-muted py-5">
                  No participants have booked this trek yet.
                </td>
              </tr>
              <tr v-for="booking in participants" :key="booking.id">
                <th scope="row" class="text-muted fw-semibold">#{{ booking.id }}</th>
                <td>
                  <div class="d-flex align-items-center gap-2">
                    <span class="so-initials" style="width: 1.9rem; height: 1.9rem; font-size: 0.66rem">
                      {{ initials(booking.user?.full_name) }}
                    </span>
                    <div>
                      <div class="fw-bold" style="color: #012d1d">
                        {{ booking.user?.full_name || `User #${booking.user_id}` }}
                      </div>
                      <div class="text-muted small">
                        @{{ booking.user?.username || "unknown" }}
                      </div>
                    </div>
                  </div>
                </td>
                <td class="small">{{ booking.user?.email || "—" }}</td>
                <td class="small">{{ booking.user?.contact || "—" }}</td>
                <td class="small">{{ formatDateTime(booking.booking_date) }}</td>
                <td>
                  <span class="so-badge" :class="statusBadgeClass(booking.status)">
                    {{ booking.status }}
                  </span>
                </td>
                <td>
                  <span class="so-badge" :class="paymentBadgeClass(booking.payment_status)">
                    {{ booking.payment_status }}
                  </span>
                </td>
                <td class="text-end">
                  <button
                    v-if="booking.status === 'Booked'"
                    type="button"
                    class="so-btn-danger"
                    :disabled="cancellingId === booking.id"
                    @click="handleCancelParticipant(booking)"
                  >
                    {{ cancellingId === booking.id ? "Cancelling..." : "Cancel" }}
                  </button>
                  <span v-else class="text-muted small">—</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>
