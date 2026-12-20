<script setup>
import { onMounted, ref } from "vue";
import api from "../../services/api";
import auth from "../../store/auth";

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
    Pending: "so-badge-orange",
    Approved: "so-badge-blue",
    Open: "so-badge-mint",
    Closed: "so-badge-slate",
    Ongoing: "so-badge-blue",
    Completed: "so-badge-dark",
  };
  return map[status] || "so-badge-slate";
}

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "so-badge-mint";
  if (diff === "Moderate") return "so-badge-orange";
  if (diff === "Hard") return "so-badge-red";
  return "so-badge-slate";
}

function occupancyPct(trek) {
  if (!trek.total_slots) return 0;
  return Math.min(100, Math.round(((trek.booked_count || 0) / trek.total_slots) * 100));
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
    <!-- Header -->
    <div class="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
      <div>
        <span class="so-eyebrow-sm">Field Operations</span>
        <h1 class="so-page-title">
          Welcome back, {{ auth.user?.full_name || "Lead Guide" }}
        </h1>
        <p class="so-page-sub">
          Manage your assigned expeditions, slot capacity, status lifecycle, and participant rosters
        </p>
      </div>
      <div class="d-flex flex-wrap align-items-center gap-2">
        <span class="so-live-pill py-2">
          <span class="so-live-dot"></span>
          Live Satellite Sync
        </span>
        <button
          type="button"
          class="so-btn-outline"
          :disabled="loading"
          @click="fetchDashboard"
        >
          <span class="material-symbols-outlined" style="font-size: 1.05rem">refresh</span>
          {{ loading ? "Refreshing..." : "Refresh" }}
        </button>
      </div>
    </div>

    <div v-if="errorMessage" class="alert alert-danger py-2" role="alert">
      {{ errorMessage }}
    </div>

    <!-- 3 KPI Cards -->
    <div class="row g-3 mb-4">
      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-primary">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Assigned Treks</span>
            <span class="so-kpi-icon so-kpi-icon-mint">
              <span class="material-symbols-outlined" style="font-size: 1.15rem">hiking</span>
            </span>
          </div>
          <div class="so-kpi-value">{{ dashboard.total_assigned_treks }}</div>
          <div class="so-kpi-sub">Ordered by upcoming start date</div>
        </div>
      </div>

      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-mint">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Open for Booking</span>
            <span class="so-kpi-icon">
              <span class="material-symbols-outlined" style="font-size: 1.15rem">how_to_reg</span>
            </span>
          </div>
          <div class="so-kpi-value" style="color: #1b4332">{{ dashboard.open_treks }}</div>
          <div class="so-kpi-sub">Currently accepting trekkers</div>
        </div>
      </div>

      <div class="col-md-4">
        <div class="so-kpi-card so-kpi-accent-orange">
          <div class="d-flex justify-content-between align-items-start">
            <span class="so-kpi-label">Trekkers Under Care</span>
            <span class="so-kpi-icon so-kpi-icon-orange">
              <span class="material-symbols-outlined" style="font-size: 1.15rem">groups</span>
            </span>
          </div>
          <div class="so-kpi-value">{{ dashboard.total_participants }}</div>
          <div class="so-kpi-sub">Registered across assigned treks</div>
        </div>
      </div>
    </div>

    <!-- Assigned Treks Grid -->
    <div class="d-flex justify-content-between align-items-center mb-3">
      <h2 class="so-card-title" style="font-size: 1.1rem">Your Assigned Expeditions</h2>
      <span class="so-badge so-badge-blue">{{ dashboard.treks.length }} assigned</span>
    </div>

    <div v-if="loading" class="so-card p-5 text-center text-muted">
      Loading assigned treks...
    </div>

    <div v-else-if="!dashboard.treks.length" class="so-card p-5 text-center text-muted">
      <span class="material-symbols-outlined mb-2" style="font-size: 2rem; color: #1b4332">route</span>
      <div class="fw-bold mb-1" style="color: #012d1d">No treks assigned yet</div>
      <div class="small">Once the administrator assigns an expedition to you, it will appear here.</div>
    </div>

    <div v-else class="row g-4">
      <div v-for="trek in dashboard.treks" :key="trek.id" class="col-lg-6">
        <div class="so-card h-100 d-flex flex-column justify-content-between">
          <div class="p-4">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
              <div class="d-flex align-items-center gap-2">
                <span class="so-badge" :class="statusBadgeClass(trek.status)">
                  {{ trek.status }}
                </span>
                <span class="text-muted small fw-semibold">#{{ trek.id }}</span>
              </div>
              <span class="so-badge" :class="difficultyBadgeClass(trek.difficulty)">
                {{ trek.difficulty }}
              </span>
            </div>

            <h3 class="so-card-title mb-1" style="font-size: 1.2rem">{{ trek.name }}</h3>
            <div class="text-muted small mb-3 d-inline-flex align-items-center gap-1">
              <span class="material-symbols-outlined" style="font-size: 0.95rem">location_on</span>
              {{ trek.location }}
            </div>

            <div class="row g-2 mb-3">
              <div class="col-sm-6">
                <div class="so-info-tile">
                  <div class="so-info-label">Departure Dates</div>
                  <div class="so-info-val">{{ trek.start_date }} &rarr; {{ trek.end_date }}</div>
                </div>
              </div>
              <div class="col-sm-6">
                <div class="so-info-tile">
                  <div class="so-info-label">Duration</div>
                  <div class="so-info-val">{{ trek.duration_days }} day(s)</div>
                </div>
              </div>
            </div>

            <!-- Capacity Bar -->
            <div class="mb-3">
              <div class="d-flex justify-content-between small mb-1">
                <span class="fw-semibold" style="color: #012d1d">
                  {{ trek.booked_count }} / {{ trek.total_slots }} Registered
                </span>
                <span class="text-muted">{{ trek.available_slots }} slots open</span>
              </div>
              <div class="so-progress-track">
                <div
                  class="so-progress-fill"
                  :style="{ width: `${occupancyPct(trek)}%` }"
                ></div>
              </div>
            </div>

            <div
              v-if="trek.instructions"
              class="p-2 px-3 rounded-2 small"
              style="background: #ffdbcd; color: #7c2e00"
            >
              <strong>Instructions:</strong> {{ trek.instructions }}
            </div>
          </div>

          <div
            class="px-4 py-3 d-flex justify-content-between align-items-center"
            style="background: #eff4ff; border-top: 1px solid #dce9ff"
          >
            <span class="small fw-semibold text-muted">
              {{ trek.booked_count }} Trekker(s) &bull; {{ trek.available_slots }} Open
            </span>
            <RouterLink :to="`/staff/treks/${trek.id}`" class="so-btn-primary">
              Open Trek Console &rarr;
            </RouterLink>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.so-info-tile {
  background: var(--so-surface-low);
  border-radius: 0.45rem;
  padding: 0.65rem 0.8rem;
}

.so-info-label {
  font-size: 0.62rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--so-on-surface-variant);
}

.so-info-val {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--so-primary);
  margin-top: 0.15rem;
}

.so-progress-track {
  height: 7px;
  border-radius: 999px;
  background: var(--so-surface-container);
  overflow: hidden;
}

.so-progress-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #1b4332, #012d1d);
  transition: width 0.25s ease;
}
</style>
