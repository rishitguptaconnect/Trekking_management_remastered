<script setup>
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import api from "../../services/api";
import toast from "../../store/toast";

const route = useRoute();
const trekId = computed(() => route.params.id);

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
    Pending: "bg-warning text-dark",
    Approved: "bg-info text-dark",
    Open: "bg-success",
    Closed: "bg-secondary",
    Ongoing: "bg-primary",
    Completed: "bg-dark",
    Booked: "bg-success",
    Cancelled: "bg-danger",
  };
  return map[status] || "bg-secondary";
}

function statusButtonConfig(nextStatus) {
  const configs = {
    Open: { label: "Open Registrations", btnClass: "btn-success" },
    Closed: { label: "Close Registrations", btnClass: "btn-secondary" },
    Ongoing: { label: "Mark as Ongoing", btnClass: "btn-primary" },
    Completed: { label: "Mark as Completed", btnClass: "btn-dark" },
  };
  return configs[nextStatus] || { label: `Set ${nextStatus}`, btnClass: "btn-outline-primary" };
}

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "bg-success";
  if (diff === "Moderate") return "bg-warning text-dark";
  if (diff === "Hard") return "bg-danger";
  return "bg-secondary";
}

function paymentBadgeClass(status) {
  if (status === "Paid") return "bg-success-subtle text-success-emphasis border";
  if (status === "Refunded") return "bg-warning-subtle text-warning-emphasis border";
  return "bg-secondary-subtle text-secondary-emphasis border";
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
  if (!validateSlots()) {
    return;
  }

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

  if (!window.confirm(confirmText)) {
    return;
  }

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
      <RouterLink to="/staff/dashboard" class="text-decoration-none small">
        &larr; Back to Assigned Treks
      </RouterLink>
    </div>

    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>
    <div v-if="successMessage" class="alert alert-success py-2" role="status">
      {{ successMessage }}
    </div>

    <div v-if="loading && !trek" class="text-center text-muted py-5">
      Loading trek operations...
    </div>

    <template v-else-if="trek">
      <div class="card shadow-sm border-0 mb-4">
        <div class="card-body p-4">
          <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-2">
            <div>
              <h1 class="h3 mb-1">
                {{ trek.name }}
                <span class="text-muted fs-6 fw-normal">#{{ trek.id }}</span>
              </h1>
              <div class="text-muted">
                {{ trek.location }} &bull; {{ trek.start_date }} to {{ trek.end_date }}
                ({{ trek.duration_days }} day(s))
              </div>
            </div>
            <div class="d-flex gap-2 align-items-center">
              <span class="badge" :class="difficultyBadgeClass(trek.difficulty)">
                {{ trek.difficulty }}
              </span>
              <span class="badge fs-6" :class="statusBadgeClass(trek.status)">
                {{ trek.status }}
              </span>
            </div>
          </div>

          <p class="mb-2 mt-3">{{ trek.description }}</p>
          <div v-if="trek.instructions" class="alert alert-light border small mb-0">
            <strong>Instructions:</strong> {{ trek.instructions }}
          </div>
        </div>
      </div>

      <div class="row g-4 mb-4">
        <div class="col-lg-6">
          <div class="card shadow-sm border-0 h-100">
            <div id="slots-form-heading" class="card-header bg-white fw-semibold">
              Slot Availability Control
            </div>
            <div class="card-body">
              <div class="d-flex flex-wrap gap-3 mb-3 small">
                <div class="border rounded px-3 py-2">
                  Total Capacity: <strong>{{ trek.total_slots }}</strong>
                </div>
                <div class="border rounded px-3 py-2">
                  Booked / Completed: <strong>{{ trek.booked_count }}</strong>
                </div>
                <div class="border rounded px-3 py-2">
                  Current Available: <strong>{{ trek.available_slots }}</strong>
                </div>
              </div>

              <div
                v-if="trek.status === 'Completed'"
                class="alert alert-secondary py-2 mb-0 small"
              >
                This trek is Completed. Slot capacity is locked at 0.
              </div>

              <form
                v-else
                aria-labelledby="slots-form-heading"
                novalidate
                @submit.prevent="handleUpdateSlots"
              >
                <div class="mb-3">
                  <label for="available-slots-input" class="form-label">
                    Available Slots (0 &ndash; {{ maxAvailableSlots }})
                  </label>
                  <input
                    id="available-slots-input"
                    v-model.number="slotInput"
                    name="available_slots"
                    type="number"
                    min="0"
                    :max="maxAvailableSlots"
                    class="form-control"
                    :class="{ 'is-invalid': slotError }"
                    :aria-invalid="slotError ? 'true' : 'false'"
                    :aria-describedby="
                      slotError ? 'slots-help slots-error' : 'slots-help'
                    "
                    required
                    @blur="validateSlots"
                    @input="slotError = ''"
                  />
                  <div id="slots-help" class="form-text">
                    Maximum openable slots: {{ maxAvailableSlots }} (Total
                    {{ trek.total_slots }} minus {{ trek.booked_count }} registered).
                  </div>
                  <div
                    v-if="slotError"
                    id="slots-error"
                    class="invalid-feedback d-block"
                  >
                    {{ slotError }}
                  </div>
                </div>

                <button
                  type="submit"
                  class="btn btn-primary"
                  :disabled="updatingSlots"
                >
                  {{ updatingSlots ? "Updating..." : "Save Available Slots" }}
                </button>
              </form>
            </div>
          </div>
        </div>

        <div class="col-lg-6">
          <div class="card shadow-sm border-0 h-100">
            <div class="card-header bg-white fw-semibold">
              Status Transition Actions
            </div>
            <div class="card-body d-flex flex-column justify-content-between">
              <div>
                <p class="small text-muted mb-3">
                  Current status:
                  <span class="badge ms-1" :class="statusBadgeClass(trek.status)">
                    {{ trek.status }}
                  </span>
                </p>

                <div v-if="allowedNextStatuses.length" class="d-flex flex-wrap gap-2">
                  <button
                    v-for="nextSt in allowedNextStatuses"
                    :key="nextSt"
                    type="button"
                    class="btn"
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

              <div class="text-muted small mt-3 pt-2 border-top">
                Lifecycle: Approved &rarr; Open &harr; Closed &rarr; Ongoing &rarr; Completed
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="card shadow-sm border-0">
        <div class="card-header bg-white d-flex justify-content-between align-items-center">
          <span class="fw-semibold">Participant Bookings</span>
          <span class="badge bg-secondary">
            {{ participants.length }} total record(s)
          </span>
        </div>

        <div
          tabindex="0"
          role="region"
          aria-label="Participant bookings"
          class="table-responsive table-region"
        >
          <table class="table table-hover align-middle mb-0">
            <thead class="table-light">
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
                <td colspan="8" class="text-center text-muted py-4">
                  No participants have booked this trek yet.
                </td>
              </tr>
              <tr v-for="booking in participants" :key="booking.id">
                <th scope="row">#{{ booking.id }}</th>
                <td>
                  <div class="fw-semibold">
                    {{ booking.user?.full_name || `User #${booking.user_id}` }}
                  </div>
                  <div class="text-muted small">
                    @{{ booking.user?.username || "unknown" }}
                  </div>
                </td>
                <td class="small">{{ booking.user?.email || "—" }}</td>
                <td class="small">{{ booking.user?.contact || "—" }}</td>
                <td class="small">{{ formatDateTime(booking.booking_date) }}</td>
                <td>
                  <span class="badge" :class="statusBadgeClass(booking.status)">
                    {{ booking.status }}
                  </span>
                </td>
                <td>
                  <span class="badge" :class="paymentBadgeClass(booking.payment_status)">
                    {{ booking.payment_status }}
                  </span>
                </td>
                <td class="text-end">
                  <button
                    v-if="booking.status === 'Booked'"
                    type="button"
                    class="btn btn-outline-danger btn-sm"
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
