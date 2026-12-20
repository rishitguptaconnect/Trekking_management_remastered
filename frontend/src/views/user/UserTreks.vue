<script setup>
import { computed, onMounted, reactive, ref } from "vue";
import api from "../../services/api";
import auth from "../../store/auth";
import toast from "../../store/toast";

const DIFFICULTIES = ["Easy", "Moderate", "Hard"];
const PER_DAY_DEMO_RATE = 1500;

const COVER_IMAGES = [
  "https://lh3.googleusercontent.com/aida-public/AB6AXuCEo-G17PimJaPVX8nT0ptBnBzDzDToDnwqxqrwpjOy9_2l0WCyoDAFwoqZFtXFAxWtBXAjHFSroAF3_xeSo7a2_ehaTmpguBeUwW772NxGSK2dd83gr21swxhLAJ5ifU6tCGVTM3TtbjFDWFxuSxe1Rs7vhF5YcQyj1fFiuKuQe6YcZJcExF5d2hbkQlA-27WTssr8AiN6pcfHAESoXV6Pws36Xj8y6q9EkvjHcww",
  "https://lh3.googleusercontent.com/aida-public/AB6AXuChhg6-SrAP-6ayn3cNzBJVow8rKXAe-vNw8I-wgoyPRfBPCkft9_Zi1Sw0cyWSIJ19Z2Hq9me4GrhzIGVYxTwUAEXnFn-yiWg2O4aDsF1Lv8PqB-EsU-r90N01BoivPUKGbP1pIj575AT9wDAHNo7ukCGnM8cnKzaD-qgM2at80EQxvPdSEOfhzv6yPmcejQRCuVwLc-FZjs5_FGm2hrUTmBROAcmQvLc6I8FvhxM",
  "https://lh3.googleusercontent.com/aida-public/AB6AXuDDRRU1zbb1XrCwHtIA5dTsn0Sh8hviWIL_aSoQQ0MQ6ct36Ghaiiqd9KYRdq1JniJ7rNZHak_q-WowP9pMTxh9F5W8Z2rPFFugvdmsAzOx5LxrdHYxHKBE0C-mDr2Wb3zRtDklMcGxvsKyLNRqemlYqT3V7E1How8ukti0okrVW4kKkRCnwk3mXZrIzbQoDUJJjypI9P4-kkpPaQZ1LzpdSqgjBGmkpQ1De7ncmfo",
];

function coverStyle(index) {
  const img = COVER_IMAGES[index % COVER_IMAGES.length];
  return {
    backgroundImage: `linear-gradient(180deg, rgba(1,45,29,0.2), rgba(1,45,29,0.6)), url('${img}')`,
  };
}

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
  if (status === "Open") return "so-badge-mint";
  if (status === "Approved") return "so-badge-blue";
  return "so-badge-slate";
}

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "so-badge-mint";
  if (diff === "Moderate") return "so-badge-orange";
  if (diff === "Hard") return "so-badge-red";
  return "so-badge-slate";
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
  return "Book Now";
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
      paymentError.value = "Enter a valid simulated UPI ID (e.g. trekker@demo).";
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

  if (!validatePaymentInput()) return;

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
      <span class="so-eyebrow-sm">Expedition Catalog</span>
      <h1 class="so-page-title">Explore &amp; Book Expeditions</h1>
      <p class="so-page-sub">
        Search upcoming departures by name, location, difficulty, or duration
      </p>
    </div>

    <div v-if="successMessage" class="alert alert-success py-2" role="status">
      {{ successMessage }}
    </div>
    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <search class="d-block mb-4">
      <form class="so-filter-bar row g-2 align-items-end" @submit.prevent="fetchTreks">
        <div class="col-lg-4 col-md-6">
          <label for="discover-q" class="so-label">Keyword (Name or Location)</label>
          <div class="so-input-group-icon">
            <span class="material-symbols-outlined">search</span>
            <input
              id="discover-q"
              v-model="filters.q"
              name="q"
              type="search"
              class="so-input"
              spellcheck="false"
              placeholder="e.g. Kedarkantha or Manali"
            />
          </div>
        </div>

        <div class="col-lg-2 col-md-6">
          <label for="discover-difficulty" class="so-label">Difficulty</label>
          <select id="discover-difficulty" v-model="filters.difficulty" name="difficulty" class="so-select">
            <option value="">All Levels</option>
            <option v-for="diff in DIFFICULTIES" :key="diff" :value="diff">
              {{ diff }}
            </option>
          </select>
        </div>

        <div class="col-lg-2 col-md-6">
          <label for="discover-location" class="so-label">Location</label>
          <select id="discover-location" v-model="filters.location" name="location" class="so-select">
            <option value="">All Locations</option>
            <option v-for="loc in locations" :key="loc" :value="loc">
              {{ loc }}
            </option>
          </select>
        </div>

        <div class="col-lg-2 col-md-6">
          <label for="discover-duration" class="so-label">Max Duration (Days)</label>
          <input
            id="discover-duration"
            v-model.number="filters.max_duration"
            name="max_duration"
            type="number"
            min="1"
            class="so-input"
            placeholder="Any"
          />
        </div>

        <div class="col-lg-2 col-md-12 d-flex gap-2">
          <button type="submit" class="so-btn-primary flex-grow-1" :disabled="loading">
            Filter
          </button>
          <button type="button" class="so-btn-outline" @click="resetFilters">
            Reset
          </button>
        </div>
      </form>
    </search>

    <div v-if="loading" class="so-card p-5 text-center text-muted">
      Searching expeditions...
    </div>

    <div v-else-if="!treks.length" class="so-card p-5 text-center text-muted">
      No Approved or Open treks match your selected filters.
    </div>

    <div v-else class="row g-4">
      <div v-for="(trek, idx) in treks" :key="trek.id" class="col-md-6 col-lg-4">
        <div class="so-card h-100 d-flex flex-column">
          <div class="so-catalog-cover" :style="coverStyle(idx)">
            <span class="so-cover-chip">{{ trek.duration_days }} Days</span>
            <span class="so-badge" :class="statusBadgeClass(trek.status)">{{ trek.status }}</span>
          </div>

          <div class="p-3 d-flex flex-column flex-grow-1">
            <div class="text-muted small fw-semibold mb-1">{{ trek.location }}</div>
            <h2 class="so-card-title mb-2" style="font-size: 1.08rem">{{ trek.name }}</h2>

            <div class="d-flex flex-wrap gap-1 mb-3">
              <span class="so-badge" :class="difficultyBadgeClass(trek.difficulty)">
                {{ trek.difficulty }}
              </span>
              <span class="so-badge so-badge-blue">
                {{ trek.available_slots }} / {{ trek.total_slots }} open
              </span>
              <span v-if="isAlreadyBooked(trek.id)" class="so-badge so-badge-dark">
                Already Booked
              </span>
            </div>

            <div class="small mb-2">
              <div><strong>Schedule:</strong> {{ trek.start_date }} &rarr; {{ trek.end_date }}</div>
              <div><strong>Guide:</strong> {{ trek.assigned_staff?.full_name || "Pending assignment" }}</div>
            </div>

            <p class="small text-secondary mb-3">{{ trek.description }}</p>

            <details v-if="trek.instructions" class="small mb-3">
              <summary class="fw-semibold" style="color: #012d1d; cursor: pointer">
                Trekker Instructions
              </summary>
              <p class="text-muted mt-1 mb-0">{{ trek.instructions }}</p>
            </details>

            <div class="mt-auto pt-3 border-top d-flex align-items-center justify-content-between gap-2">
              <div>
                <div class="small text-muted" style="font-size: 0.64rem; font-weight: 700">EST. FEE</div>
                <div class="fw-bold" style="color: #012d1d; font-size: 1.05rem">
                  &#8377;{{ ((trek.duration_days || 1) * PER_DAY_DEMO_RATE).toLocaleString("en-IN") }}
                </div>
              </div>
              <button
                type="button"
                :class="canBook(trek) ? 'so-btn-primary' : 'so-btn-outline'"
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

    <!-- Stitch-Styled Expedition Checkout & Payment Simulation Modal -->
    <dialog ref="paymentDialog" aria-labelledby="payment-dialog-title" class="so-dialog">
      <form novalidate @submit.prevent="confirmSimulatedPayment">
        <div class="so-dialog-head-dark">
          <div>
            <div style="font-size: 0.64rem; font-weight: 700; letter-spacing: 0.08em; color: #a5d0b9">
              EXPEDITION CHECKOUT
            </div>
            <h1 id="payment-dialog-title" class="mb-1" style="font-family: var(--so-font-display); font-size: 1.25rem; font-weight: 700">
              Complete Booking &amp; Payment
            </h1>
            <span class="so-badge so-badge-orange">
              Demo Mode &mdash; Do Not Enter Real Credentials
            </span>
          </div>
          <button
            type="button"
            class="btn-close btn-close-white"
            aria-label="Close payment modal"
            @click="closePaymentModal"
          ></button>
        </div>

        <div v-if="selectedTrek" class="p-4">
          <div v-if="paymentError" class="alert alert-danger py-2" role="alert">
            {{ paymentError }}
          </div>

          <div class="p-3 rounded-3 mb-3" style="background: #eff4ff; border: 1px solid #dce9ff">
            <div class="d-flex justify-content-between align-items-start gap-2">
              <div>
                <div class="fw-bold" style="color: #012d1d; font-size: 1rem">
                  {{ selectedTrek.name }}
                </div>
                <div class="text-muted small">
                  {{ selectedTrek.location }} &bull; {{ selectedTrek.duration_days }} Day(s)
                </div>
              </div>
              <span class="so-badge so-badge-mint">Slots Verified</span>
            </div>
          </div>

          <div class="row g-2 mb-3">
            <div class="col-sm-6">
              <div class="p-2 px-3 rounded-2 border">
                <div style="font-size: 0.62rem; font-weight: 700; color: #717973">DEPARTURE DATES</div>
                <div class="small fw-bold" style="color: #012d1d">
                  {{ selectedTrek.start_date }} &rarr; {{ selectedTrek.end_date }}
                </div>
              </div>
            </div>
            <div class="col-sm-6">
              <div class="p-2 px-3 rounded-2 border">
                <div style="font-size: 0.62rem; font-weight: 700; color: #717973">GROUP SIZE</div>
                <div class="small fw-bold" style="color: #012d1d">1 Trekker (Solo Dispatch)</div>
              </div>
            </div>
          </div>

          <fieldset class="mb-3">
            <legend class="so-label mb-2">Choose Payment Method</legend>
            <div class="row g-2">
              <div class="col-6">
                <label class="so-pay-opt w-100" :class="{ 'is-selected': paymentForm.method === 'UPI' }">
                  <input
                    id="pay-mode-upi"
                    v-model="paymentForm.method"
                    type="radio"
                    name="payment_method"
                    value="UPI"
                    class="me-2"
                    @change="paymentError = ''"
                  />
                  <span>UPI Instant Pay</span>
                </label>
              </div>
              <div class="col-6">
                <label class="so-pay-opt w-100" :class="{ 'is-selected': paymentForm.method === 'CARD' }">
                  <input
                    id="pay-mode-card"
                    v-model="paymentForm.method"
                    type="radio"
                    name="payment_method"
                    value="CARD"
                    class="me-2"
                    @change="paymentError = ''"
                  />
                  <span>Card (Simulated)</span>
                </label>
              </div>
            </div>
          </fieldset>

          <div v-if="paymentForm.method === 'UPI'" class="mb-3">
            <label for="sim-upi-id" class="so-label">
              Simulated UPI ID <span class="text-danger" aria-hidden="true">*</span>
            </label>
            <input
              id="sim-upi-id"
              v-model="paymentForm.upiId"
              type="text"
              class="so-input"
              :aria-invalid="paymentError ? 'true' : 'false'"
              placeholder="trekker@demo"
              spellcheck="false"
              required
              @blur="validatePaymentInput"
              @input="paymentError = ''"
            />
          </div>

          <div v-else class="row g-3 mb-3">
            <div class="col-sm-8">
              <label for="sim-card-holder" class="so-label">
                Mock Cardholder Name <span class="text-danger" aria-hidden="true">*</span>
              </label>
              <input
                id="sim-card-holder"
                v-model="paymentForm.cardHolder"
                type="text"
                class="so-input"
                :aria-invalid="paymentError ? 'true' : 'false'"
                required
                @blur="validatePaymentInput"
                @input="paymentError = ''"
              />
            </div>
            <div class="col-sm-4">
              <label for="sim-card-last4" class="so-label">Last 4 Digits</label>
              <input
                id="sim-card-last4"
                v-model="paymentForm.cardLast4"
                type="text"
                inputmode="numeric"
                maxlength="4"
                pattern="\d{4}"
                class="so-input"
                :aria-invalid="paymentError ? 'true' : 'false'"
                required
                @blur="validatePaymentInput"
                @input="paymentError = ''"
              />
            </div>
          </div>

          <div class="p-3 rounded-2" style="background: #f8f9ff; border: 1px solid #e5eeff">
            <div class="d-flex justify-content-between small text-muted mb-1">
              <span>Expedition Fee ({{ selectedTrek.duration_days }} Days &times; &#8377;{{ PER_DAY_DEMO_RATE.toLocaleString("en-IN") }})</span>
              <span>&#8377;{{ simulatedAmount.toLocaleString("en-IN") }}</span>
            </div>
            <div class="d-flex justify-content-between fw-bold pt-2 border-top" style="color: #012d1d">
              <span>Total Due (Simulated)</span>
              <span>&#8377;{{ simulatedAmount.toLocaleString("en-IN") }}</span>
            </div>
          </div>
        </div>

        <div class="so-dialog-foot">
          <button type="button" class="so-btn-outline" @click="closePaymentModal">Cancel</button>
          <button type="submit" class="so-btn-primary" :disabled="Boolean(bookingTrekId)">
            <span class="material-symbols-outlined" style="font-size: 1rem">lock</span>
            {{
              bookingTrekId
                ? "Confirming..."
                : `Confirm & Pay ₹${simulatedAmount.toLocaleString("en-IN")}`
            }}
          </button>
        </div>
      </form>
    </dialog>
  </div>
</template>

<style scoped>
.so-catalog-cover {
  height: 155px;
  background-color: #1b4332;
  background-size: cover;
  background-position: center;
  padding: 0.75rem;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
}

.so-cover-chip {
  background: rgba(1, 45, 29, 0.9);
  color: #ffffff;
  font-size: 0.66rem;
  font-weight: 700;
  padding: 0.25rem 0.55rem;
  border-radius: 0.3rem;
}

.so-pay-opt {
  display: flex;
  align-items: center;
  padding: 0.6rem 0.85rem;
  border-radius: 0.45rem;
  border: 1px solid var(--so-outline-variant);
  background: #ffffff;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.so-pay-opt.is-selected {
  border-color: var(--so-primary-container);
  background: var(--so-primary-fixed);
  color: #002114;
}
</style>
