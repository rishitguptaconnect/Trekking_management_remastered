<script setup>
import { onMounted, ref } from "vue";
import api from "../services/api";
import auth, { getDashboardPath } from "../store/auth";

const stats = ref({
  total_treks: 0,
  open_treks: 0,
  completed_treks: 0,
  total_trekkers: 0,
  upcoming_open_treks: [],
});
const loading = ref(true);
const errorMessage = ref("");

function difficultyBadgeClass(diff) {
  if (diff === "Easy") return "bg-success";
  if (diff === "Moderate") return "bg-warning text-dark";
  if (diff === "Hard") return "bg-danger";
  return "bg-secondary";
}

async function fetchPublicStats() {
  loading.value = true;
  errorMessage.value = "";
  try {
    const data = await api.get("/public/stats");
    stats.value = {
      total_treks: data.total_treks ?? 0,
      open_treks: data.open_treks ?? 0,
      completed_treks: data.completed_treks ?? 0,
      total_trekkers: data.total_trekkers ?? 0,
      upcoming_open_treks: data.upcoming_open_treks || [],
    };
  } catch (err) {
    errorMessage.value = err.message || "Unable to load live platform overview.";
  } finally {
    loading.value = false;
  }
}

onMounted(fetchPublicStats);
</script>

<template>
  <div>
    <section class="bg-dark text-white rounded-4 shadow-sm p-4 p-md-5 mb-4">
      <div class="row align-items-center g-4">
        <div class="col-lg-8">
          <span class="badge bg-success mb-2">Trekking Management</span>
          <h1 class="display-6 fw-bold mb-3">
            Plan, Lead, and Book Guided Mountain Expeditions
          </h1>
          <p class="lead text-white-50 mb-4">
            Discover upcoming treks with live slot availability, assigned trek
            leaders, automated reminders, and instant booking history exports.
          </p>

          <div class="d-flex flex-wrap gap-2">
            <template v-if="!auth.isAuthenticated">
              <RouterLink to="/login" class="btn btn-primary btn-lg px-4">
                Sign In
              </RouterLink>
              <RouterLink to="/register" class="btn btn-success btn-lg px-4">
                Register as Trekker
              </RouterLink>
            </template>

            <template v-else>
              <RouterLink
                :to="getDashboardPath(auth.role)"
                class="btn btn-success btn-lg px-4"
              >
                Go to My Dashboard
              </RouterLink>
              <RouterLink
                v-if="auth.role === 'user'"
                to="/user/treks"
                class="btn btn-outline-light btn-lg px-4"
              >
                Explore All Treks
              </RouterLink>
            </template>
          </div>
        </div>

        <div class="col-lg-4 text-lg-end">
          <div class="p-3 rounded-3 bg-secondary bg-opacity-25 border border-secondary">
            <div class="small text-uppercase text-white-50 fw-semibold mb-1">
              Live Platform Status
            </div>
            <div class="h4 fw-bold text-white mb-1">
              {{ stats.open_treks }} Open Expedition(s)
            </div>
            <div class="small text-white-50">
              Real-time capacity &bull; Verified trek leaders
            </div>
          </div>
        </div>
      </div>
    </section>

    <div v-if="errorMessage" class="alert alert-warning py-2" role="alert">
      {{ errorMessage }}
    </div>

    <section aria-label="Platform statistics" class="row g-3 mb-4">
      <div class="col-6 col-lg-3">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Total Treks
            </div>
            <div class="display-6 fw-bold my-1">{{ stats.total_treks }}</div>
            <div class="text-muted small">Curated mountain routes</div>
          </div>
        </div>
      </div>

      <div class="col-6 col-lg-3">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Open Treks
            </div>
            <div class="display-6 fw-bold my-1 text-success">
              {{ stats.open_treks }}
            </div>
            <div class="text-muted small">Accepting registrations</div>
          </div>
        </div>
      </div>

      <div class="col-6 col-lg-3">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Completed Treks
            </div>
            <div class="display-6 fw-bold my-1 text-primary">
              {{ stats.completed_treks }}
            </div>
            <div class="text-muted small">Successfully concluded</div>
          </div>
        </div>
      </div>

      <div class="col-6 col-lg-3">
        <div class="card shadow-sm border-0 h-100">
          <div class="card-body">
            <div class="text-muted small text-uppercase fw-semibold">
              Registered Trekkers
            </div>
            <div class="display-6 fw-bold my-1 text-dark">
              {{ stats.total_trekkers }}
            </div>
            <div class="text-muted small">Active community members</div>
          </div>
        </div>
      </div>
    </section>

    <section aria-labelledby="public-upcoming-heading">
      <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <h2 id="public-upcoming-heading" class="h4 mb-0">
          Upcoming Open Treks
        </h2>
        <RouterLink
          v-if="!auth.isAuthenticated"
          to="/register"
          class="small text-decoration-none"
        >
          Create a Trekker account to book &rarr;
        </RouterLink>
        <RouterLink
          v-else-if="auth.role === 'user'"
          to="/user/treks"
          class="small text-decoration-none"
        >
          Filter all open treks &rarr;
        </RouterLink>
      </div>

      <div v-if="loading" class="text-center text-muted py-5">
        Loading upcoming open treks...
      </div>

      <div
        v-else-if="!stats.upcoming_open_treks.length"
        class="card shadow-sm border-0"
      >
        <div class="card-body text-center text-muted py-5">
          No open upcoming treks are listed right now. Check back soon!
        </div>
      </div>

      <div v-else class="row g-4">
        <div
          v-for="trek in stats.upcoming_open_treks"
          :key="trek.id"
          class="col-md-6 col-xl-3"
        >
          <div class="card shadow-sm border-0 h-100">
            <div class="card-body d-flex flex-column">
              <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
                <h3 class="h6 fw-bold mb-0">{{ trek.name }}</h3>
                <span class="badge bg-success">{{ trek.status }}</span>
              </div>

              <div class="text-muted small mb-2">
                {{ trek.location }} &bull; {{ trek.duration_days }} day(s)
              </div>

              <div class="d-flex flex-wrap gap-1 mb-2">
                <span class="badge" :class="difficultyBadgeClass(trek.difficulty)">
                  {{ trek.difficulty }}
                </span>
                <span class="badge bg-light text-dark border">
                  {{ trek.available_slots }} / {{ trek.total_slots }} slots open
                </span>
              </div>

              <div class="small mb-2">
                <strong>Dates:</strong> {{ trek.start_date }} &rarr;
                {{ trek.end_date }}
              </div>

              <p class="small text-secondary mb-3 flex-grow-1">
                {{ trek.description }}
              </p>

              <div class="pt-2 border-top mt-auto">
                <RouterLink
                  v-if="!auth.isAuthenticated"
                  to="/login"
                  class="btn btn-outline-primary btn-sm w-100"
                >
                  Sign In to Book
                </RouterLink>
                <RouterLink
                  v-else-if="auth.role === 'user'"
                  to="/user/treks"
                  class="btn btn-success btn-sm w-100"
                >
                  Book Now
                </RouterLink>
                <RouterLink
                  v-else
                  :to="getDashboardPath(auth.role)"
                  class="btn btn-outline-secondary btn-sm w-100"
                >
                  Open Dashboard
                </RouterLink>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>
