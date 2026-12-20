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
  if (status === "Booked") return "so-badge-mint";
  if (status === "Cancelled") return "so-badge-red";
  if (status === "Completed") return "so-badge-dark";
  return "so-badge-slate";
}

function paymentBadgeClass(status) {
  if (status === "Paid") return "so-badge-mint";
  if (status === "Refunded") return "so-badge-orange";
  return "so-badge-slate";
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

function selectStatus(status) {
  filters.status = status;
  fetchBookings();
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
    <div class="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
      <div>
        <span class="so-eyebrow-sm">Admin Portal</span>
        <h1 class="so-page-title">Expedition Bookings &amp; Permits</h1>
        <p class="so-page-sub">
          Complete booking ledger, payment states, and cancellation history
        </p>
      </div>
      <span class="so-badge so-badge-blue py-2 px-3">
        Showing {{ bookings.length }} record(s)
      </span>
    </div>

    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <!-- Status Pills -->
    <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-3">
      <div class="so-tab-bar" role="group" aria-label="Filter bookings by status">
        <button
          type="button"
          class="so-tab-pill"
          :class="{ 'is-active': filters.status === '' }"
          @click="selectStatus('')"
        >
          All
        </button>
        <button
          v-for="st in BOOKING_STATUSES"
          :key="st"
          type="button"
          class="so-tab-pill"
          :class="{ 'is-active': filters.status === st }"
          @click="selectStatus(st)"
        >
          {{ st }}
        </button>
      </div>
    </div>

    <form class="so-filter-bar row g-2 align-items-end mb-4" @submit.prevent="fetchBookings">
      <div class="col-md-5">
        <label for="booking-search" class="so-label">Search by Booking ID, Trekker, or Trek</label>
        <div class="so-input-group-icon">
          <span class="material-symbols-outlined">search</span>
          <input
            id="booking-search"
            v-model="filters.q"
            type="search"
            class="so-input"
            placeholder="e.g. 1, Rohan, or Kedarkantha"
          />
        </div>
      </div>
      <div class="col-md-4">
        <label for="booking-status" class="so-label">Filter by Booking Status</label>
        <select
          id="booking-status"
          v-model="filters.status"
          class="so-select"
          @change="fetchBookings"
        >
          <option value="">All Statuses</option>
          <option v-for="st in BOOKING_STATUSES" :key="st" :value="st">
            {{ st }}
          </option>
        </select>
      </div>
      <div class="col-md-3 d-flex gap-2">
        <button type="submit" class="so-btn-primary flex-grow-1" :disabled="loading">
          Search
        </button>
        <button type="button" class="so-btn-outline" @click="resetFilters">
          Reset
        </button>
      </div>
    </form>

    <div class="so-card">
      <div tabindex="0" role="region" aria-label="Bookings history table" class="so-table-wrap">
        <table class="so-table">
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Trekker</th>
              <th scope="col">Trek &amp; Departure</th>
              <th scope="col">Booked On</th>
              <th scope="col">Status</th>
              <th scope="col">Payment</th>
              <th scope="col">Cancelled At</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="7" class="text-center text-muted py-5">Loading bookings...</td>
            </tr>
            <tr v-else-if="!bookings.length">
              <td colspan="7" class="text-center text-muted py-5">
                No bookings match your search criteria.
              </td>
            </tr>
            <tr v-for="booking in bookings" :key="booking.id">
              <th scope="row" class="text-muted fw-semibold">#{{ booking.id }}</th>
              <td>
                <div class="fw-bold" style="color: #012d1d">
                  {{ booking.user?.full_name || `User #${booking.user_id}` }}
                </div>
                <div class="text-muted small">{{ booking.user?.email || "" }}</div>
              </td>
              <td>
                <div class="fw-semibold" style="color: #0b1c30">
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
                <span class="so-badge" :class="bookingBadgeClass(booking.status)">
                  {{ booking.status }}
                </span>
              </td>
              <td>
                <span class="so-badge" :class="paymentBadgeClass(booking.payment_status)">
                  {{ booking.payment_status }}
                </span>
              </td>
              <td class="small text-muted">{{ formatDateTime(booking.cancelled_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
