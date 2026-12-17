<script setup>
import { onMounted, reactive, ref } from "vue";
import api from "../../services/api";

const BOOKING_STATUSES = ["Booked", "Cancelled", "Completed"];

const bookings = ref([]);
const loading = ref(false);
const errorMessage = ref("");

const filters = reactive({
  q: "",
  status: "",
});

function bookingBadgeClass(status) {
  if (status === "Booked") return "bg-success";
  if (status === "Cancelled") return "bg-danger";
  if (status === "Completed") return "bg-dark";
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

async function fetchBookings() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const params = new URLSearchParams();
    if (filters.q.trim()) params.set("q", filters.q.trim());
    if (filters.status) params.set("status", filters.status);
    const qs = params.toString() ? `?${params.toString()}` : "";

    const data = await api.get(`/admin/bookings${qs}`);
    bookings.value = data.bookings || [];
  } catch (err) {
    errorMessage.value = err.message || "Failed to load bookings history.";
  } finally {
    loading.value = false;
  }
}

function resetFilters() {
  filters.q = "";
  filters.status = "";
  fetchBookings();
}

onMounted(fetchBookings);
</script>

<template>
  <div>
    <div class="mb-4">
      <h1 class="h3 mb-0">Bookings History</h1>
      <p class="text-muted small mb-0">
        Complete booking records across all trekkers and treks
      </p>
    </div>

    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <form class="card shadow-sm border-0 mb-4" @submit.prevent="fetchBookings">
      <div class="card-body row g-2 align-items-end">
        <div class="col-md-5">
          <label for="booking-search" class="form-label small mb-1">
            Search by Booking ID, Trekker Name, or Trek Name
          </label>
          <input
            id="booking-search"
            v-model="filters.q"
            type="search"
            class="form-control"
            placeholder="e.g. 1, Rohan, or Kedarkantha"
          />
        </div>
        <div class="col-md-4">
          <label for="booking-status" class="form-label small mb-1">
            Filter by Booking Status
          </label>
          <select
            id="booking-status"
            v-model="filters.status"
            class="form-select"
            @change="fetchBookings"
          >
            <option value="">All Statuses</option>
            <option v-for="st in BOOKING_STATUSES" :key="st" :value="st">
              {{ st }}
            </option>
          </select>
        </div>
        <div class="col-md-3 d-flex gap-2">
          <button type="submit" class="btn btn-dark flex-grow-1" :disabled="loading">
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

    <div class="card shadow-sm border-0">
      <div
        tabindex="0"
        role="region"
        aria-label="Bookings history table"
        class="table-responsive table-region"
      >
        <table class="table table-hover align-middle mb-0">
          <thead class="table-light">
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Trekker</th>
              <th scope="col">Trek</th>
              <th scope="col">Booked On</th>
              <th scope="col">Status</th>
              <th scope="col">Payment</th>
              <th scope="col">Cancelled At</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="7" class="text-center text-muted py-4">
                Loading bookings...
              </td>
            </tr>
            <tr v-else-if="!bookings.length">
              <td colspan="7" class="text-center text-muted py-4">
                No bookings match your search criteria.
              </td>
            </tr>
            <tr v-for="booking in bookings" :key="booking.id">
              <th scope="row">#{{ booking.id }}</th>
              <td>
                <div class="fw-semibold">
                  {{ booking.user?.full_name || `User #${booking.user_id}` }}
                </div>
                <div class="text-muted small">
                  {{ booking.user?.email || "" }}
                </div>
              </td>
              <td>
                <div class="fw-semibold">
                  {{ booking.trek?.name || `Trek #${booking.trek_id}` }}
                </div>
                <div class="text-muted small">
                  {{ booking.trek?.location }}
                  <span v-if="booking.trek?.start_date">
                    &bull; {{ booking.trek.start_date }}
                  </span>
                </div>
              </td>
              <td class="small">{{ formatDateTime(booking.booking_date) }}</td>
              <td>
                <span class="badge" :class="bookingBadgeClass(booking.status)">
                  {{ booking.status }}
                </span>
              </td>
              <td>
                <span class="badge" :class="paymentBadgeClass(booking.payment_status)">
                  {{ booking.payment_status }}
                </span>
              </td>
              <td class="small text-muted">
                {{ formatDateTime(booking.cancelled_at) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
