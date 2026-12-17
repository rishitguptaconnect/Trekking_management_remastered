<script setup>
import { onMounted, ref } from "vue";
import api from "../../services/api";

const dashboard = ref({
  upcoming_treks: [],
  active_bookings: [],
  booked_trek_ids: [],
  completed_count: 0,
  cancelled_count: 0,
});
const loading = ref(true);
const errorMessage = ref("");

function statusBadgeClass(status) {
  const map = {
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

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "bg-success";
  if (diff === "Moderate") return "bg-warning text-dark";
  if (diff === "Hard") return "bg-danger";
  return "bg-secondary";
}

function formatDateTime(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString();
}

function isBooked(trekId) {
  return dashboard.value.booked_trek_ids.includes(trekId);
}

async function fetchDashboard() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const data = await api.get("/user/dashboard");
    dashboard.value = {
      upcoming_treks: data.upcoming_treks || [],
      active_bookings: data.active_bookings || [],
      booked_trek_ids: data.booked_trek_ids || [],
      completed_count: data.completed_count ?? 0,
      cancelled_count: data.cancelled_count ?? 0,
    };
  } catch (err) {
    errorMessage.value = err.message || "Failed to load trekker dashboard.";
  } finally {
    loading.value = false;
  }
}

onMounted(fetchDashboard);
</script>

<template>
  <div>
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
      <div>
        <h1 class="h3 mb-0">Trekker Dashboard</h1>
        <p class="text-muted small mb-0">
          Your active trek registrations and upcoming adventures
        </p>
      </div>
      <div class="d-flex gap-2">
        <RouterLink to="/user/treks" class="btn btn-primary btn-sm">
          Explore Treks
        </RouterLink>
        <button
          type="button"
          class="btn btn-outline-secondary btn-sm"
          :disabled="loading"
          @click="fetchDashboard"
        >
          {{ loading ? "Refreshing..." : "Refresh" }}
        </button>
      </div>
    </div>

    <div v-if="errorMessage" class="alert alert-danger" role="alert">
      {{ errorMessage }}
    </div>

    <div class="row g-3 mb-4">
      <div class="col-md-4">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Active Bookings
            </div>
            <div class="display-6 fw-bold my-1 text-success">
              {{ dashboard.active_bookings.length }}
            </div>
            <div class="text-muted small">Currently confirmed treks</div>
          </div>
        </div>
      </div>

      <div class="col-md-4">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Completed Treks
            </div>
            <div class="display-6 fw-bold my-1 text-dark">
              {{ dashboard.completed_count }}
            </div>
            <div class="text-muted small">Finished expeditions</div>
          </div>
        </div>
      </div>

      <div class="col-md-4">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Cancelled Bookings
            </div>
            <div class="display-6 fw-bold my-1 text-secondary">
              {{ dashboard.cancelled_count }}
            </div>
            <div class="text-muted small">Past cancellations</div>
          </div>
        </div>
      </div>
    </div>

    <section class="card shadow-sm border-0 mb-4" aria-labelledby="active-bookings-heading">
      <div class="card-header bg-white d-flex justify-content-between align-items-center">
        <h2 id="active-bookings-heading" class="h6 mb-0 fw-semibold">
          Active Bookings Snapshot
        </h2>
        <RouterLink to="/user/bookings" class="small text-decoration-none">
          Full booking history &rarr;
        </RouterLink>
      </div>
      <div
        tabindex="0"
        role="region"
        aria-labelledby="active-bookings-heading"
        class="table-responsive table-region"
      >
        <table class="table table-hover align-middle mb-0">
          <thead class="table-light">
            <tr>
              <th scope="col">Booking ID</th>
              <th scope="col">Trek &amp; Location</th>
              <th scope="col">Dates</th>
              <th scope="col">Trek Status</th>
              <th scope="col">Staff Guide</th>
              <th scope="col">Booked On</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="6" class="text-center text-muted py-4">
                Loading active bookings...
              </td>
            </tr>
            <tr v-else-if="!dashboard.active_bookings.length">
              <td colspan="6" class="text-center text-muted py-4">
                You have no active bookings yet.
                <RouterLink to="/user/treks" class="ms-1">
                  Browse open treks
                </RouterLink>
              </td>
            </tr>
            <tr v-for="booking in dashboard.active_bookings" :key="booking.id">
              <th scope="row">#{{ booking.id }}</th>
              <td>
                <div class="fw-semibold">{{ booking.trek?.name || `Trek #${booking.trek_id}` }}</div>
                <div class="text-muted small">{{ booking.trek?.location }}</div>
              </td>
              <td class="small">
                <div>{{ booking.trek?.start_date }} &rarr; {{ booking.trek?.end_date }}</div>
                <div class="text-muted">{{ booking.trek?.duration_days }} day(s)</div>
              </td>
              <td>
                <span
                  class="badge"
                  :class="statusBadgeClass(booking.trek?.status || booking.status)"
                >
                  {{ booking.trek?.status || booking.status }}
                </span>
              </td>
              <td class="small">
                {{ booking.trek?.assigned_staff?.full_name || "Assigned" }}
              </td>
              <td class="small text-muted">
                {{ formatDateTime(booking.booking_date) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section aria-labelledby="upcoming-treks-heading">
      <div class="d-flex justify-content-between align-items-center mb-3">
        <h2 id="upcoming-treks-heading" class="h5 mb-0">Upcoming Treks</h2>
        <RouterLink to="/user/treks" class="small text-decoration-none">
          Search &amp; filter all treks &rarr;
        </RouterLink>
      </div>

      <div v-if="loading" class="text-center text-muted py-4">
        Loading upcoming treks...
      </div>

      <div
        v-else-if="!dashboard.upcoming_treks.length"
        class="card shadow-sm border-0"
      >
        <div class="card-body text-center text-muted py-4">
          No upcoming Approved or Open treks scheduled right now.
        </div>
      </div>

      <div v-else class="row g-3">
        <div
          v-for="trek in dashboard.upcoming_treks"
          :key="trek.id"
          class="col-md-6 col-lg-4"
        >
          <div class="card shadow-sm border-0 h-100">
            <div class="card-body d-flex flex-column">
              <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
                <h3 class="h6 fw-bold mb-0">{{ trek.name }}</h3>
                <span class="badge" :class="statusBadgeClass(trek.status)">
                  {{ trek.status }}
                </span>
              </div>

              <div class="text-muted small mb-2">
                {{ trek.location }} &bull; {{ trek.duration_days }} day(s)
              </div>

              <div class="small mb-2">
                <strong>Dates:</strong> {{ trek.start_date }} to {{ trek.end_date }}
              </div>

              <div class="d-flex flex-wrap gap-2 align-items-center mb-3">
                <span class="badge" :class="difficultyBadgeClass(trek.difficulty)">
                  {{ trek.difficulty }}
                </span>
                <span class="badge bg-light text-dark border">
                  {{ trek.available_slots }} / {{ trek.total_slots }} slots left
                </span>
                <span v-if="isBooked(trek.id)" class="badge bg-primary">
                  Already Booked
                </span>
              </div>

              <div class="mt-auto">
                <RouterLink
                  to="/user/treks"
                  class="btn btn-outline-primary btn-sm w-100"
                >
                  {{ isBooked(trek.id) ? "View in Treks" : "View & Book" }}
                </RouterLink>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
