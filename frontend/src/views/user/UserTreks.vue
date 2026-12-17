<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import api from "../../services/api";
import auth from "../../store/auth";
import toast from "../../store/toast";

const DIFFICULTIES = ["Easy", "Moderate", "Hard"];
const PER_DAY_DEMO_RATE = 1500;

const treks = ref([]);
const bookedTrekIds = ref([]);
const locations = ref([]);
const loading = ref(false);
const bookingTrekId = ref(null);
const errorMessage = ref("");
const successMessage = ref("");

const filters = reactive({
  q: "",
  difficulty: "",
  location: "",
  max_duration: "",
});

const paymentDialog = ref(null);
const selectedTrek = ref(null);
const paymentForm = reactive({
  method: "UPI",
  upiId: "",
  cardHolder: "",
  cardLast4: "4242",
});
const paymentError = ref("");

const simulatedAmount = computed(() => {
  if (!selectedTrek.value) return 0;
  return (selectedTrek.value.duration_days || 1) * PER_DAY_DEMO_RATE;
});

function localTodayIso() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function statusBadgeClass(status) {
  if (status === "Open") return "bg-success";
  if (status === "Approved") return "bg-info text-dark";
  return "bg-secondary";
}

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "bg-success";
  if (diff === "Moderate") return "bg-warning text-dark";
  if (diff === "Hard") return "bg-danger";
  return "bg-secondary";
}

function isAlreadyBooked(trekId) {
  return bookedTrekIds.value.includes(trekId);
}

function isUpcoming(startDate) {
  if (!startDate) return false;
  return startDate >= localTodayIso();
}

function canBook(trek) {
  return (
    Boolean(trek.is_bookable) &&
    !isAlreadyBooked(trek.id) &&
    isUpcoming(trek.start_date) &&
    Boolean(trek.assigned_staff_id)
  );
}

function bookButtonLabel(trek) {
  if (bookingTrekId.value === trek.id) return "Processing...";
  if (isAlreadyBooked(trek.id)) return "Already Booked";
  if (trek.status !== "Open") return "Registrations Not Open";
  if ((trek.available_slots || 0) <= 0) return "Sold Out";
  if (!isUpcoming(trek.start_date)) return "Departure Passed";
  return "Book Trek";
}

async function fetchTreks() {
  loading.value = true;
  errorMessage.value = "";

  try {
    const params = new URLSearchParams();
    if (filters.q.trim()) params.set("q", filters.q.trim());
    if (filters.difficulty) params.set("difficulty", filters.difficulty);
    if (filters.location) params.set("location", filters.location);
    if (filters.max_duration !== "" && filters.max_duration !== null) {
      params.set("max_duration", String(filters.max_duration));
    }

    const qs = params.toString() ? `?${params.toString()}` : "";
    const data = await api.get(`/user/treks${qs}`);
    treks.value = data.treks || [];
    bookedTrekIds.value = data.booked_trek_ids || [];
    locations.value = data.locations || [];
  } catch (err) {
    errorMessage.value = err.message || "Failed to load treks.";
  } finally {
    loading.value = false;
  }
}

function resetFilters() {
  filters.q = "";
  filters.difficulty = "";
  filters.location = "";
  filters.max_duration = "";
  fetchTreks();
}

function openPaymentModal(trek) {
  selectedTrek.value = trek;
  paymentError.value = "";
  paymentForm.method = "UPI";
  paymentForm.upiId = `${auth.user?.username || "trekker"}@demo`;
  paymentForm.cardHolder = auth.user?.full_name || "Demo Trekker";
  paymentForm.cardLast4 = "4242";
  paymentDialog.value?.showModal();
}

function closePaymentModal() {
  paymentDialog.value?.close();
}

function validatePaymentInput() {
  if (paymentForm.method === "UPI") {
    const upi = paymentForm.upiId.trim();
    if (!upi || !upi.includes("@")) {
      paymentError.value =
        "Enter a valid simulated UPI ID (e.g. trekker@demo).";
      return false;
    }
  } else {
    if (!paymentForm.cardHolder.trim()) {
      paymentError.value = "Enter a cardholder name for the simulation.";
      return false;
    }
    if (!/^\d{4}$/.test(paymentForm.cardLast4.trim())) {
      paymentError.value = "Enter any 4-digit mock card suffix (e.g. 4242).";
      return false;
    }
  }
  paymentError.value = "";
  return true;
}

async function confirmSimulatedPayment() {
  if (!selectedTrek.value) return;
  errorMessage.value = "";
  successMessage.value = "";

  if (!validatePaymentInput()) {
    return;
  }

  const trek = selectedTrek.value;
  bookingTrekId.value = trek.id;

  try {
    await api.post(`/user/treks/${trek.id}/book`, {
      payment_method: paymentForm.method,
    });
    if (!bookedTrekIds.value.includes(trek.id)) {
      bookedTrekIds.value.push(trek.id);
    }
    trek.available_slots = Math.max(0, (trek.available_slots || 0) - 1);
    trek.booked_count = (trek.booked_count || 0) + 1;
    trek.is_bookable = trek.status === "Open" && trek.available_slots > 0;

    closePaymentModal();
    successMessage.value = `Payment simulated (${paymentForm.method}) and booking confirmed for "${trek.name}"!`;
    toast.success(successMessage.value);
  } catch (err) {
    paymentError.value = err.message || "Could not complete booking.";
    toast.error(paymentError.value);
    await fetchTreks();
  } finally {
    bookingTrekId.value = null;
  }
}

onMounted(fetchTreks);
</script>

<template>
  <div>
    <div class="mb-4">
      <h1 class="h3 mb-0">Explore &amp; Book Treks</h1>
      <p class="text-muted small mb-0">
        Search upcoming treks by name, location, difficulty, or duration
      </p>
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
          <div class="col-lg-4 col-md-6">
            <label for="discover-q" class="form-label small mb-1">
              Keyword (Name or Location)
            </label>
            <input
              id="discover-q"
              v-model="filters.q"
              name="q"
              type="search"
              class="form-control"
              spellcheck="false"
              placeholder="e.g. Kedarkantha or Manali"
            />
          </div>

          <div class="col-lg-2 col-md-6">
            <label for="discover-difficulty" class="form-label small mb-1">
              Difficulty
            </label>
            <select
              id="discover-difficulty"
              v-model="filters.difficulty"
              name="difficulty"
              class="form-select"
            >
              <option value="">All Levels</option>
              <option v-for="diff in DIFFICULTIES" :key="diff" :value="diff">
                {{ diff }}
              </option>
            </select>
          </div>

          <div class="col-lg-2 col-md-6">
            <label for="discover-location" class="form-label small mb-1">
              Location
            </label>
            <select
              id="discover-location"
              v-model="filters.location"
              name="location"
              class="form-select"
            >
              <option value="">All Locations</option>
              <option v-for="loc in locations" :key="loc" :value="loc">
                {{ loc }}
              </option>
            </select>
          </div>

          <div class="col-lg-2 col-md-6">
            <label for="discover-duration" class="form-label small mb-1">
              Max Duration (Days)
            </label>
            <input
              id="discover-duration"
              v-model.number="filters.max_duration"
              name="max_duration"
              type="number"
              min="1"
              class="form-control"
              placeholder="Any"
            />
          </div>

          <div class="col-lg-2 col-md-12 d-flex gap-2">
            <button
              type="submit"
              class="btn btn-dark flex-grow-1"
              :disabled="loading"
            >
              Filter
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

    <div v-if="loading" class="text-center text-muted py-5">
      Searching treks...
    </div>

    <div v-else-if="!treks.length" class="card shadow-sm border-0">
      <div class="card-body text-center text-muted py-5">
        No Approved or Open treks match your selected filters.
      </div>
    </div>

    <div v-else class="row g-4">
      <div v-for="trek in treks" :key="trek.id" class="col-md-6 col-lg-4">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body d-flex flex-column">
            <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
              <h2 class="h5 fw-bold mb-0">{{ trek.name }}</h2>
              <span class="badge" :class="statusBadgeClass(trek.status)">
                {{ trek.status }}
              </span>
            </div>

            <div class="text-muted small mb-2">
              {{ trek.location }} &bull; {{ trek.duration_days }} day(s)
            </div>

            <div class="d-flex flex-wrap gap-2 mb-3">
              <span class="badge" :class="difficultyBadgeClass(trek.difficulty)">
                {{ trek.difficulty }}
              </span>
              <span class="badge bg-light text-dark border">
                {{ trek.available_slots }} / {{ trek.total_slots }} slots available
              </span>
              <span v-if="isAlreadyBooked(trek.id)" class="badge bg-primary">
                Already Booked
              </span>
            </div>

            <div class="small mb-2">
              <div>
                <strong>Schedule:</strong> {{ trek.start_date }} &rarr;
                {{ trek.end_date }}
              </div>
              <div>
                <strong>Guide:</strong>
                {{ trek.assigned_staff?.full_name || "Pending assignment" }}
              </div>
            </div>

            <p class="small text-secondary mb-3">{{ trek.description }}</p>

            <details v-if="trek.instructions" class="small mb-3">
              <summary class="fw-semibold text-dark">
                Trekker Instructions
              </summary>
              <p class="text-muted mt-1 mb-0">{{ trek.instructions }}</p>
            </details>

            <div class="mt-auto pt-2 border-top">
              <button
                type="button"
                class="btn w-100"
                :class="canBook(trek) ? 'btn-success' : 'btn-outline-secondary'"
                :disabled="!canBook(trek) || bookingTrekId === trek.id"
                @click="openPaymentModal(trek)"
              >
                {{ bookButtonLabel(trek) }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <dialog
      ref="paymentDialog"
      aria-labelledby="payment-dialog-title"
      class="app-dialog border-0 rounded-3 shadow p-0"
    >
      <form novalidate @submit.prevent="confirmSimulatedPayment">
        <div class="p-3 border-bottom d-flex justify-content-between align-items-center bg-light">
          <div>
            <h1 id="payment-dialog-title" class="h5 mb-0">
              Payment Simulation
            </h1>
            <span class="badge bg-warning text-dark mt-1">
              Demo Mode &mdash; Do Not Enter Real Credentials
            </span>
          </div>
          <button
            type="button"
            class="btn-close"
            aria-label="Close payment modal"
            @click="closePaymentModal"
          ></button>
        </div>

        <div v-if="selectedTrek" class="p-4">
          <div v-if="paymentError" class="alert alert-danger py-2" role="alert">
            {{ paymentError }}
          </div>

          <div class="border rounded-3 p-3 bg-light mb-3">
            <div class="d-flex justify-content-between align-items-start">
              <div>
                <div class="fw-bold">{{ selectedTrek.name }}</div>
                <div class="text-muted small">
                  {{ selectedTrek.location }} &bull;
                  {{ selectedTrek.start_date }} to {{ selectedTrek.end_date }}
                </div>
              </div>
              <div class="text-end">
                <div class="small text-muted">Simulated Fee</div>
                <div class="h5 fw-bold text-success mb-0">
                  &#8377;{{ simulatedAmount.toLocaleString("en-IN") }}
                </div>
              </div>
            </div>
          </div>

          <fieldset class="mb-3">
            <legend class="form-label fw-semibold fs-6 mb-2">
              Choose Payment Method
            </legend>
            <div class="d-flex gap-3">
              <div class="form-check">
                <input
                  id="pay-mode-upi"
                  v-model="paymentForm.method"
                  class="form-check-input"
                  type="radio"
                  name="payment_method"
                  value="UPI"
                  @change="paymentError = ''"
                />
                <label class="form-check-label" for="pay-mode-upi">
                  UPI Instant Pay
                </label>
              </div>
              <div class="form-check">
                <input
                  id="pay-mode-card"
                  v-model="paymentForm.method"
                  class="form-check-input"
                  type="radio"
                  name="payment_method"
                  value="CARD"
                  @change="paymentError = ''"
                />
                <label class="form-check-label" for="pay-mode-card">
                  Card (Simulated)
                </label>
              </div>
            </div>
          </fieldset>

          <div v-if="paymentForm.method === 'UPI'" class="mb-2">
            <label for="sim-upi-id" class="form-label">
              Simulated UPI ID <span class="text-danger" aria-hidden="true">*</span>
            </label>
            <input
              id="sim-upi-id"
              v-model="paymentForm.upiId"
              type="text"
              class="form-control"
              :aria-invalid="paymentError ? 'true' : 'false'"
              placeholder="trekker@demo"
              spellcheck="false"
              required
              @blur="validatePaymentInput"
              @input="paymentError = ''"
            />
          </div>

          <div v-else class="row g-3 mb-2">
            <div class="col-sm-8">
              <label for="sim-card-holder" class="form-label">
                Mock Cardholder Name <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="sim-card-holder"
                v-model="paymentForm.cardHolder"
                type="text"
                class="form-control"
                :aria-invalid="paymentError ? 'true' : 'false'"
                required
                @blur="validatePaymentInput"
                @input="paymentError = ''"
              />
            </div>
            <div class="col-sm-4">
              <label for="sim-card-last4" class="form-label">
                Mock Last 4 Digits
              </label>
              <input
                id="sim-card-last4"
                v-model="paymentForm.cardLast4"
                type="text"
                inputmode="numeric"
                maxlength="4"
                pattern="\d{4}"
                class="form-control"
                :aria-invalid="paymentError ? 'true' : 'false'"
                required
                @blur="validatePaymentInput"
                @input="paymentError = ''"
              />
            </div>
          </div>
        </div>

        <div class="p-3 border-top bg-light d-flex justify-content-end gap-2">
          <button
            type="button"
            class="btn btn-outline-secondary"
            @click="closePaymentModal"
          >
            Cancel
          </button>
          <button
            type="submit"
            class="btn btn-success"
            :disabled="Boolean(bookingTrekId)"
          >
            {{
              bookingTrekId
                ? "Confirming..."
                : `Pay ₹${simulatedAmount.toLocaleString("en-IN")} & Confirm Booking`
            }}
          </button>
        </div>
      </form>
    </dialog>
  </div>
</template>
