<script setup>
import Chart from "chart.js/auto";
import { nextTick, onBeforeUnmount, onMounted, onUnmounted, ref } from "vue";
import api from "../../services/api";
import toast from "../../store/toast";

const stats = ref(null);
const loading = ref(true);
const errorMessage = ref("");
const jobFeedback = ref("");
const triggeringJob = ref(false);

const popularCanvas = ref(null);
const statusCanvas = ref(null);
const monthlyCanvas = ref(null);

let popularChartInstance = null;
let statusChartInstance = null;
let monthlyChartInstance = null;
let feedbackTimer = null;

function clearJobFeedback() {
  if (feedbackTimer !== null) {
    clearTimeout(feedbackTimer);
    feedbackTimer = null;
  }
  jobFeedback.value = "";
}

function showJobFeedback(message) {
  clearJobFeedback();
  jobFeedback.value = message;
  feedbackTimer = setTimeout(() => {
    jobFeedback.value = "";
    feedbackTimer = null;
  }, 4000);
}

function destroyCharts() {
  if (popularChartInstance) {
    popularChartInstance.destroy();
    popularChartInstance = null;
  }
  if (statusChartInstance) {
    statusChartInstance.destroy();
    statusChartInstance = null;
  }
  if (monthlyChartInstance) {
    monthlyChartInstance.destroy();
    monthlyChartInstance = null;
  }
}

function renderCharts() {
  destroyCharts();
  if (!stats.value) return;

  const popList = stats.value.popular_treks || [];
  if (popularCanvas.value && popList.length) {
    popularChartInstance = new Chart(popularCanvas.value, {
      type: "bar",
      data: {
        labels: popList.map((t) =>
          t.name.length > 18 ? `${t.name.slice(0, 18)}…` : t.name
        ),
        datasets: [
          {
            label: "Active / Completed Bookings",
            data: popList.map((t) => t.booked_count),
            backgroundColor: "rgba(13, 110, 253, 0.78)",
            borderColor: "#0d6efd",
            borderWidth: 1,
            borderRadius: 4,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { precision: 0 },
          },
        },
      },
    });
  }

  const dist =
    stats.value.status_distribution || stats.value.treks_by_status || {};
  const statusKeys = [
    "Pending",
    "Approved",
    "Open",
    "Closed",
    "Ongoing",
    "Completed",
  ];
  const statusValues = statusKeys.map((k) => dist[k] || 0);
  const totalStatusCount = statusValues.reduce((a, b) => a + b, 0);

  if (statusCanvas.value && totalStatusCount > 0) {
    statusChartInstance = new Chart(statusCanvas.value, {
      type: "doughnut",
      data: {
        labels: statusKeys,
        datasets: [
          {
            data: statusValues,
            backgroundColor: [
              "#ffc107",
              "#0dcaf0",
              "#198754",
              "#6c757d",
              "#0d6efd",
              "#212529",
            ],
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: "bottom",
          },
        },
      },
    });
  }

  const monthly = stats.value.monthly_bookings || { labels: [], counts: [] };
  if (monthlyCanvas.value && monthly.labels?.length) {
    monthlyChartInstance = new Chart(monthlyCanvas.value, {
      type: "line",
      data: {
        labels: monthly.labels,
        datasets: [
          {
            label: "Trekker Participations",
            data: monthly.counts,
            borderColor: "#198754",
            backgroundColor: "rgba(25, 135, 84, 0.14)",
            fill: true,
            tension: 0.3,
            pointRadius: 4,
            pointHoverRadius: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: {
            beginAtZero: true,
            ticks: { precision: 0 },
          },
        },
      },
    });
  }
}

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

async function fetchDashboard() {
  loading.value = true;
  errorMessage.value = "";
  clearJobFeedback();
  try {
    stats.value = await api.get("/admin/dashboard");
    await nextTick();
    renderCharts();
  } catch (err) {
    errorMessage.value = err.message || "Failed to load admin dashboard.";
  } finally {
    loading.value = false;
  }
}

async function triggerJob(endpoint, payload = {}) {
  clearJobFeedback();
  errorMessage.value = "";
  triggeringJob.value = true;
  try {
    const res = await api.post(endpoint, payload);
    const cleanMessage = endpoint.includes("monthly-report")
      ? "Monthly activity report has been queued and will be sent shortly."
      : endpoint.includes("daily-reminders")
        ? "Daily trek reminders have been queued and will be sent shortly."
        : res.message || "Background job has been queued.";
    showJobFeedback(cleanMessage);
    toast.info(cleanMessage);
  } catch (err) {
    errorMessage.value = err.message || "Failed to enqueue background job.";
    toast.error(errorMessage.value);
  } finally {
    triggeringJob.value = false;
  }
}

function triggerCurrentMonthReport() {
  const now = new Date();
  triggerJob("/admin/jobs/monthly-report", {
    year: now.getFullYear(),
    month: now.getMonth() + 1,
  });
}

onMounted(fetchDashboard);
onBeforeUnmount(clearJobFeedback);
onUnmounted(destroyCharts);
</script>

<template>
  <div>
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
      <div>
        <h1 class="h3 mb-0">Admin Dashboard</h1>
        <p class="text-muted small mb-0">
          System overview, Chart.js analytics, and operational snapshots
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
    <div
      v-if="jobFeedback"
      class="alert alert-info alert-dismissible py-2 d-flex align-items-center justify-content-between"
      role="status"
    >
      <span>{{ jobFeedback }}</span>
      <button
        type="button"
        class="btn-close position-static ms-3 p-1"
        aria-label="Dismiss notification"
        @click="clearJobFeedback"
      ></button>
    </div>

    <div v-if="loading && !stats" class="text-center py-5 text-muted">
      Loading dashboard metrics...
    </div>

    <template v-else-if="stats">
      <div class="row g-3 mb-4">
        <div class="col-sm-6 col-xl">
          <div class="card shadow-sm h-100 border-0">
            <div class="card-body">
              <div class="text-muted small text-uppercase fw-semibold">
                Total Treks
              </div>
              <div class="display-6 fw-bold my-1">{{ stats.total_treks }}</div>
              <RouterLink to="/admin/treks" class="small text-decoration-none">
                Manage treks &rarr;
              </RouterLink>
            </div>
          </div>
        </div>

        <div class="col-sm-6 col-xl">
          <div
            class="card shadow-sm h-100 border-0"
            :class="{
              'border-start border-warning border-4': stats.unassigned_treks > 0,
            }"
          >
            <div class="card-body">
              <div class="text-muted small text-uppercase fw-semibold">
                Unassigned Treks
              </div>
              <div class="display-6 fw-bold my-1 text-warning-emphasis">
                {{ stats.unassigned_treks }}
              </div>
              <RouterLink to="/admin/treks" class="small text-decoration-none">
                Assign staff &rarr;
              </RouterLink>
            </div>
          </div>
        </div>

        <div class="col-sm-6 col-xl">
          <div class="card shadow-sm h-100 border-0">
            <div class="card-body">
              <div class="text-muted small text-uppercase fw-semibold">
                Trek Staff
              </div>
              <div class="display-6 fw-bold my-1">{{ stats.total_staff }}</div>
              <RouterLink to="/admin/staff" class="small text-decoration-none">
                Manage staff &rarr;
              </RouterLink>
            </div>
          </div>
        </div>

        <div class="col-sm-6 col-xl">
          <div class="card shadow-sm h-100 border-0">
            <div class="card-body">
              <div class="text-muted small text-uppercase fw-semibold">
                Trekkers
              </div>
              <div class="display-6 fw-bold my-1">{{ stats.total_users }}</div>
              <RouterLink to="/admin/users" class="small text-decoration-none">
                Manage trekkers &rarr;
              </RouterLink>
            </div>
          </div>
        </div>

        <div class="col-sm-6 col-xl">
          <div class="card shadow-sm h-100 border-0">
            <div class="card-body">
              <div class="text-muted small text-uppercase fw-semibold">
                Bookings
              </div>
              <div class="display-6 fw-bold my-1">
                {{ stats.total_bookings }}
              </div>
              <RouterLink
                to="/admin/bookings"
                class="small text-decoration-none"
              >
                View history &rarr;
              </RouterLink>
            </div>
          </div>
        </div>
      </div>

      <div class="row g-4 mb-4">
        <div class="col-lg-4">
          <div class="card shadow-sm border-0 h-100">
            <div class="card-header bg-white fw-semibold">
              Most Popular Treks
            </div>
            <div class="card-body">
              <div
                v-if="!stats.popular_treks?.length"
                class="text-center text-muted py-5 small"
              >
                No trek data available yet.
              </div>
              <div v-else style="position: relative; height: 250px">
                <canvas
                  ref="popularCanvas"
                  role="img"
                  aria-label="Bar chart of most popular treks by booking count"
                ></canvas>
              </div>
            </div>
          </div>
        </div>

        <div class="col-lg-4">
          <div class="card shadow-sm border-0 h-100">
            <div class="card-header bg-white fw-semibold">
              Trek Status Distribution
            </div>
            <div class="card-body">
              <div
                v-if="stats.total_treks === 0"
                class="text-center text-muted py-5 small"
              >
                No treks created yet.
              </div>
              <div v-else style="position: relative; height: 250px">
                <canvas
                  ref="statusCanvas"
                  role="img"
                  aria-label="Doughnut chart of trek counts grouped by status"
                ></canvas>
              </div>
            </div>
          </div>
        </div>

        <div class="col-lg-4">
          <div class="card shadow-sm border-0 h-100">
            <div class="card-header bg-white fw-semibold">
              Monthly Booking Participation (6M)
            </div>
            <div class="card-body">
              <div style="position: relative; height: 250px">
                <canvas
                  ref="monthlyCanvas"
                  role="img"
                  aria-label="Line chart of monthly trek booking participations over the last 6 months"
                ></canvas>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="row g-3 mb-4">
        <div class="col-md-7">
          <div class="card shadow-sm border-0 h-100">
            <div class="card-header bg-white fw-semibold">Treks by Status</div>
            <div class="card-body d-flex flex-wrap gap-2 align-items-center">
              <div
                v-for="(count, status) in stats.treks_by_status"
                :key="status"
                class="border rounded px-3 py-2 d-flex align-items-center gap-2"
              >
                <span class="badge" :class="statusBadgeClass(status)">
                  {{ status }}
                </span>
                <span class="fw-bold">{{ count }}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="col-md-5">
          <div class="card shadow-sm border-0 h-100">
            <div class="card-header bg-white fw-semibold">
              Treks by Difficulty
            </div>
            <div class="card-body d-flex flex-wrap gap-2 align-items-center">
              <div
                v-for="(count, diff) in stats.treks_by_difficulty"
                :key="diff"
                class="border rounded px-3 py-2 d-flex align-items-center gap-2"
              >
                <span class="badge" :class="difficultyBadgeClass(diff)">
                  {{ diff }}
                </span>
                <span class="fw-bold">{{ count }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="row g-4">
        <div class="col-lg-6">
          <div class="card shadow-sm border-0 h-100">
            <div class="card-header bg-white d-flex justify-content-between align-items-center">
              <span class="fw-semibold">Top 5 Popular Treks</span>
              <RouterLink to="/admin/treks" class="small text-decoration-none">
                View all
              </RouterLink>
            </div>
            <div
              tabindex="0"
              role="region"
              aria-label="Popular treks"
              class="table-responsive table-region"
            >
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th scope="col">Trek</th>
                    <th scope="col">Difficulty</th>
                    <th scope="col">Status</th>
                    <th scope="col">Booked</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="!stats.popular_treks.length">
                    <td colspan="4" class="text-center text-muted py-4">
                      No treks created yet.
                    </td>
                  </tr>
                  <tr v-for="trek in stats.popular_treks" :key="trek.id">
                    <th scope="row" class="fw-semibold">
                      {{ trek.name }}
                      <div class="text-muted small fw-normal">
                        {{ trek.location }}
                      </div>
                    </th>
                    <td>
                      <span
                        class="badge"
                        :class="difficultyBadgeClass(trek.difficulty)"
                      >
                        {{ trek.difficulty }}
                      </span>
                    </td>
                    <td>
                      <span class="badge" :class="statusBadgeClass(trek.status)">
                        {{ trek.status }}
                      </span>
                    </td>
                    <td>
                      <span class="fw-semibold">{{ trek.booked_count }}</span>
                      / {{ trek.total_slots }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="col-lg-6">
          <div class="card shadow-sm border-0 h-100">
            <div class="card-header bg-white d-flex justify-content-between align-items-center">
              <span class="fw-semibold">Latest 5 Bookings</span>
              <RouterLink
                to="/admin/bookings"
                class="small text-decoration-none"
              >
                View all
              </RouterLink>
            </div>
            <div
              tabindex="0"
              role="region"
              aria-label="Recent bookings"
              class="table-responsive table-region"
            >
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th scope="col">ID</th>
                    <th scope="col">Trekker</th>
                    <th scope="col">Trek</th>
                    <th scope="col">Status</th>
                    <th scope="col">Booked At</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="!stats.recent_bookings.length">
                    <td colspan="5" class="text-center text-muted py-4">
                      No bookings recorded yet.
                    </td>
                  </tr>
                  <tr v-for="booking in stats.recent_bookings" :key="booking.id">
                    <th scope="row">#{{ booking.id }}</th>
                    <td>
                      {{
                        booking.user?.full_name || `User #${booking.user_id}`
                      }}
                    </td>
                    <td>
                      {{ booking.trek?.name || `Trek #${booking.trek_id}` }}
                    </td>
                    <td>
                      <span
                        class="badge"
                        :class="statusBadgeClass(booking.status)"
                      >
                        {{ booking.status }}
                      </span>
                    </td>
                    <td class="small text-muted">
                      {{ formatDateTime(booking.booking_date) }}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <div class="card shadow-sm border-0 mt-4">
        <div class="card-body d-flex flex-wrap justify-content-between align-items-center gap-3">
          <div>
            <div class="fw-semibold">
              Scheduled Celery Jobs (On-Demand Trigger)
            </div>
            <div class="text-muted small">
              Trigger daily trek reminders or monthly activity email reports immediately via Celery
            </div>
          </div>
          <div class="d-flex flex-wrap gap-2">
            <button
              type="button"
              class="btn btn-outline-primary btn-sm"
              :disabled="triggeringJob"
              @click="triggerJob('/admin/jobs/daily-reminders')"
            >
              Run Daily Reminders
            </button>
            <button
              type="button"
              class="btn btn-outline-dark btn-sm"
              :disabled="triggeringJob"
              @click="triggerJob('/admin/jobs/monthly-report')"
            >
              Send Previous Month Report
            </button>
            <button
              type="button"
              class="btn btn-outline-secondary btn-sm"
              :disabled="triggeringJob"
              @click="triggerCurrentMonthReport"
            >
              Send Current Month Report
            </button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
