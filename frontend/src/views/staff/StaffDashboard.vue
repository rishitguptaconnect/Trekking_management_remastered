<script setup>
import { onMounted, ref } from "vue";
import api from "../../services/api";

const dashboard = ref({
  treks: [],
  total_assigned_treks: 0,
  total_participants: 0,
  open_treks: 0,
});
const loading = ref(true);
const errorMessage = ref("");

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

async function fetchDashboard() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const data = await api.get("/staff/dashboard");
    dashboard.value = {
      treks: data.treks || [],
      total_assigned_treks: data.total_assigned_treks ?? (data.treks || []).length,
      total_participants: data.total_participants ?? 0,
      open_treks: data.open_treks ?? 0,
    };
  } catch (err) {
    errorMessage.value = err.message || "Failed to load staff dashboard.";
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
        <h1 class="h3 mb-0">Trek Staff Dashboard</h1>
        <p class="text-muted small mb-0">
          Manage your assigned treks, slot availability, status lifecycle, and participants
        </p>
      </div>
      <button
        type="button"
        class="btn btn-outline-secondary btn-sm"
        :disabled="loading"
        @click="fetchDashboard"
      >
        {{ loading ? "Refreshing..." : "Refresh" }}
      </button>
    </div>

    <div v-if="errorMessage" class="alert alert-danger" role="alert">
      {{ errorMessage }}
    </div>

    <div class="row g-3 mb-4">
      <div class="col-md-4">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Assigned Treks
            </div>
            <div class="display-6 fw-bold my-1">
              {{ dashboard.total_assigned_treks }}
            </div>
            <div class="text-muted small">Ordered by upcoming start date</div>
          </div>
        </div>
      </div>

      <div class="col-md-4">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Open for Booking
            </div>
            <div class="display-6 fw-bold my-1 text-success">
              {{ dashboard.open_treks }}
            </div>
            <div class="text-muted small">Currently accepting trekkers</div>
          </div>
        </div>
      </div>

      <div class="col-md-4">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Total Participants
            </div>
            <div class="display-6 fw-bold my-1 text-primary">
              {{ dashboard.total_participants }}
            </div>
            <div class="text-muted small">Registered across assigned treks</div>
          </div>
        </div>
      </div>
    </div>

    <div class="card shadow-sm border-0">
      <div class="card-header bg-white fw-semibold">Your Assigned Treks</div>
      <div
        tabindex="0"
        role="region"
        aria-label="Assigned treks"
        class="table-responsive table-region"
      >
        <table class="table table-hover align-middle mb-0">
          <thead class="table-light">
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Trek &amp; Location</th>
              <th scope="col">Schedule</th>
              <th scope="col">Difficulty</th>
              <th scope="col">Registered</th>
              <th scope="col">Available Slots</th>
              <th scope="col">Status</th>
              <th scope="col" class="text-end">Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading">
              <td colspan="8" class="text-center text-muted py-4">
                Loading assigned treks...
              </td>
            </tr>
            <tr v-else-if="!dashboard.treks.length">
              <td colspan="8" class="text-center text-muted py-4">
                No treks are currently assigned to you.
              </td>
            </tr>
            <tr v-for="trek in dashboard.treks" :key="trek.id">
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
              <td>
                <strong>{{ trek.booked_count }}</strong> / {{ trek.total_slots }}
              </td>
              <td>{{ trek.available_slots }}</td>
              <td>
                <span class="badge" :class="statusBadgeClass(trek.status)">
                  {{ trek.status }}
                </span>
              </td>
              <td class="text-end">
                <RouterLink
                  :to="`/staff/treks/${trek.id}`"
                  class="btn btn-primary btn-sm"
                >
                  Manage
                </RouterLink>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
